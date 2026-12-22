from decimal import Decimal

from django.test import TestCase, override_settings

from accounts.models import User
from core.testing import client_for, days, make_hotel, make_user
from payments.models import Payment
from reservations import services as rs


@override_settings(HOTEL_TAX_RATE="0.10")
class PaymentTests(TestCase):
    def setUp(self):
        self.h = make_hotel()
        self.cust = make_user("alice")
        self.rec = make_user("rita", User.Role.RECEPTIONIST)
        self.res = rs.create_reservation(user=self.cust, room=self.h["r101"], check_in=days(2),
                                         check_out=days(4), guests=2)  # 2 x 3000 = 6000
        self.fd = client_for(self.rec)

    def pay(self, amount, client=None, **kw):
        return (client or self.fd).post("/api/payments/", {"reservation": self.res.id, "amount": amount,
                                                           "method": kw.pop("method", "CASH"), **kw}, format="json")

    def test_invoice_calculation(self):  # FR-023, FR-026
        res = self.fd.post(f"/api/reservations/{self.res.id}/invoice/")
        self.assertEqual(res.status_code, 201)
        self.assertEqual(Decimal(res.data["subtotal"]), Decimal("6000.00"))
        self.assertEqual(Decimal(res.data["tax"]), Decimal("600.00"))
        self.assertEqual(Decimal(res.data["total"]), Decimal("6600.00"))

    def test_invoice_is_idempotent(self):
        a = self.fd.post(f"/api/reservations/{self.res.id}/invoice/").data["number"]
        b = self.fd.post(f"/api/reservations/{self.res.id}/invoice/").data["number"]
        self.assertEqual(a, b)

    def test_negative_and_zero_payments_rejected(self):  # test case from SRS section 14
        self.assertEqual(self.pay(-5).status_code, 400)
        self.assertEqual(self.pay(0).status_code, 400)
        self.assertEqual(Payment.objects.count(), 0)

    def test_overpayment_rejected(self):
        self.assertEqual(self.pay("6600.01").status_code, 400)

    def test_partial_then_full_payment(self):  # FR-024, FR-025
        self.assertEqual(self.pay("1000").status_code, 201)
        self.fd.post(f"/api/reservations/{self.res.id}/invoice/")
        data = self.fd.get(f"/api/reservations/{self.res.id}/invoice/").data
        self.assertEqual(data["balance"]["payment_status"], "PARTIAL")
        self.assertEqual(self.pay("5600").status_code, 201)
        data = self.fd.get(f"/api/reservations/{self.res.id}/invoice/").data
        self.assertEqual(data["balance"]["payment_status"], "PAID")
        self.assertEqual(self.pay("1").status_code, 400)

    def test_customer_cannot_record_payment(self):
        self.assertEqual(self.pay(100, client=client_for(self.cust)).status_code, 403)

    def test_customer_sees_only_own_payments(self):  # FR-027, NFR-007
        self.pay("500")
        self.assertEqual(len(client_for(self.cust).get("/api/payments/").data), 1)
        self.assertEqual(len(client_for(make_user("other")).get("/api/payments/").data), 0)

    def test_other_customer_cannot_read_invoice(self):
        self.fd.post(f"/api/reservations/{self.res.id}/invoice/")
        self.assertEqual(client_for(make_user("other")).get(f"/api/reservations/{self.res.id}/invoice/").status_code, 404)
        self.assertEqual(client_for(self.cust).get(f"/api/reservations/{self.res.id}/invoice/").status_code, 200)

    def test_refund_restores_balance(self):
        pid = self.pay("6600").data["id"]
        self.assertEqual(self.fd.post(f"/api/payments/{pid}/refund/").status_code, 200)
        self.assertEqual(self.fd.post(f"/api/payments/{pid}/refund/").status_code, 400)
        self.assertEqual(self.pay("100").status_code, 201)

    def test_no_payment_for_cancelled_reservation(self):
        rs.cancel_reservation(self.res)
        self.assertEqual(self.pay(100).status_code, 400)


    # ---- payment methods ----
    def test_bkash_requires_transaction_id(self):
        self.assertEqual(self.pay(100, method="BKASH").status_code, 400)
        self.assertEqual(self.pay(100, method="BKASH", reference="ab").status_code, 400)
        self.assertEqual(self.pay(100, method="BKASH", reference="9C7A1B2D3E").status_code, 201)

    def test_duplicate_transaction_id_rejected(self):
        self.assertEqual(self.pay(100, method="NAGAD", reference="TX12345678").status_code, 201)
        self.assertEqual(self.pay(100, method="NAGAD", reference="tx12345678").status_code, 400)

    def test_refunded_transaction_id_can_be_reused(self):
        pid = self.pay(100, method="ROCKET", reference="RK998877").data["id"]
        self.fd.post(f"/api/payments/{pid}/refund/")
        self.assertEqual(self.pay(100, method="ROCKET", reference="RK998877").status_code, 201)

    def test_card_number_like_reference_rejected(self):
        self.assertEqual(self.pay(100, method="CARD", reference="4111111111111111").status_code, 400)
        self.assertEqual(self.pay(100, method="CARD", reference="4111 1111 1111 1111").status_code, 400)
        self.assertEqual(self.pay(100, method="CARD", reference="4111-1111-1111-1111").status_code, 400)
        self.assertEqual(self.pay(100, method="CARD", reference="SLIP-00421").status_code, 201)

    def test_invoice_balance_uses_issued_invoice_total(self):
        self.fd.post(f"/api/reservations/{self.res.id}/invoice/")
        with override_settings(HOTEL_TAX_RATE="0.20"):
            data = self.fd.get(f"/api/reservations/{self.res.id}/invoice/").data
        self.assertEqual(Decimal(str(data["total"])), Decimal("6600.00"))
        self.assertEqual(Decimal(str(data["balance"]["total"])), Decimal("6600.00"))
        self.assertEqual(Decimal(str(data["balance"]["due"])), Decimal("6600.00"))

    def test_cash_needs_no_reference_and_unknown_method_rejected(self):
        self.assertEqual(self.pay(100, method="CASH").status_code, 201)
        self.assertEqual(self.pay(100, method="CRYPTO").status_code, 400)

    def test_dashboard_revenue_by_method(self):
        self.pay(100, method="CASH")
        self.pay(200, method="BKASH", reference="BK0000001")
        data = self.fd.get("/api/analytics/dashboard/").data
        self.assertEqual(data["revenue_by_payment_method"], {"CASH": "100.00", "BKASH": "200.00"})
