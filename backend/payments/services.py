from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from reservations.models import Reservation

from .models import Invoice, Payment

TWO = Decimal("0.01")


def money(value):
    return Decimal(value).quantize(TWO, rounding=ROUND_HALF_UP)


def calculate_charges(reservation):
    """subtotal = room charge (nights x rate, stored on the reservation); tax added on top."""
    subtotal = money(reservation.total_price)
    tax = money(subtotal * Decimal(str(settings.HOTEL_TAX_RATE)))
    return {"subtotal": subtotal, "tax": tax, "total": subtotal + tax}


@transaction.atomic
def generate_invoice(reservation):
    reservation = Reservation.objects.select_for_update().get(pk=reservation.pk)
    existing = Invoice.objects.filter(reservation=reservation).first()
    if existing:
        return existing
    if reservation.status == Reservation.Status.CANCELLED:
        raise ValidationError({"status": "Cancelled reservations cannot be invoiced."})
    charges = calculate_charges(reservation)
    number = f"INV-{timezone.localdate():%Y%m%d}-{reservation.pk:05d}"
    return Invoice.objects.create(reservation=reservation, number=number, **charges)


def balance(reservation):
    invoice = Invoice.objects.filter(reservation=reservation).first()
    total = money(invoice.total) if invoice else calculate_charges(reservation)["total"]
    paid = reservation.payments.filter(status=Payment.Status.PAID).aggregate(s=Sum("amount"))["s"] or Decimal("0")
    paid = money(paid)
    due = total - paid
    state = "PAID" if due <= 0 else ("PARTIAL" if paid > 0 else "UNPAID")
    return {"total": total, "paid": paid, "due": max(due, Decimal("0")), "payment_status": state}


@transaction.atomic
def record_payment(*, reservation, amount, method, user, reference=""):
    reservation = Reservation.objects.select_for_update().get(pk=reservation.pk)
    amount = money(amount)
    if amount <= 0:
        raise ValidationError({"amount": "Payment amount must be greater than zero."})
    if reservation.status == Reservation.Status.CANCELLED:
        raise ValidationError({"reservation": "Cannot record payments for a cancelled reservation."})
    reference = (reference or "").strip()
    if method != Payment.Method.CASH:
        if len(reference) < 4:
            raise ValidationError({"reference": "Enter the transaction ID or slip number for non-cash payments."})
        if any(ch.isspace() for ch in reference) and method in (Payment.Method.BKASH, Payment.Method.NAGAD, Payment.Method.ROCKET):
            raise ValidationError({"reference": "A mobile-banking transaction ID has no spaces."})
        digits = reference.replace(" ", "").replace("-", "")
        if digits.isdigit() and len(digits) in (13, 15, 16) and method == Payment.Method.CARD:
            raise ValidationError({"reference": "This looks like a card number. Never enter card numbers; use the slip number."})
        if Payment.objects.filter(method=method, reference__iexact=reference, status=Payment.Status.PAID).exists():
            raise ValidationError({"reference": "This transaction ID has already been recorded."})
    current = balance(reservation)
    if amount > current["due"]:
        raise ValidationError({"amount": f"Amount exceeds the outstanding balance ({current['due']})."})
    return Payment.objects.create(reservation=reservation, amount=amount, method=method,
                                  reference=reference, recorded_by=user)


@transaction.atomic
def refund_payment(payment):
    payment = Payment.objects.select_for_update().get(pk=payment.pk)
    if payment.status == Payment.Status.REFUNDED:
        raise ValidationError({"status": "This payment was already refunded."})
    payment.status = Payment.Status.REFUNDED
    payment.save(update_fields=["status"])
    return payment
