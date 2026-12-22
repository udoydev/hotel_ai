from django.test import TestCase

from accounts.models import User
from core.testing import client_for, days, make_hotel, make_user
from reservations.models import Reservation


def book(client, room, ci, co, guests=1, **extra):
    return client.post("/api/reservations/", {"room": room.id, "check_in": str(ci), "check_out": str(co),
                                              "guests": guests, **extra}, format="json")


class BookingRuleTests(TestCase):
    def setUp(self):
        self.h = make_hotel()
        self.alice, self.bob = make_user("alice"), make_user("bob")
        self.ca, self.cb = client_for(self.alice), client_for(self.bob)

    def test_booking_confirmed_and_priced(self):  # FR-016, FR-023
        res = book(self.ca, self.h["r101"], days(5), days(8), guests=2)
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["status"], "CONFIRMED")
        self.assertEqual(str(res.data["total_price"]), "9000.00")  # 3 nights x 3000

    def test_overlapping_booking_rejected(self):  # FR-019, AC-005
        self.assertEqual(book(self.ca, self.h["r101"], days(10), days(12)).status_code, 201)
        res = book(self.cb, self.h["r101"], days(11), days(13))
        self.assertEqual(res.status_code, 400)
        self.assertEqual(Reservation.objects.filter(room=self.h["r101"]).count(), 1)

    def test_contained_and_enclosing_overlaps_rejected(self):
        book(self.ca, self.h["r101"], days(10), days(15))
        self.assertEqual(book(self.cb, self.h["r101"], days(11), days(13)).status_code, 400)  # inside
        self.assertEqual(book(self.cb, self.h["r101"], days(8), days(20)).status_code, 400)   # around
        self.assertEqual(book(self.cb, self.h["r101"], days(9), days(11)).status_code, 400)   # left edge
        self.assertEqual(book(self.cb, self.h["r101"], days(14), days(16)).status_code, 400)  # right edge

    def test_back_to_back_stays_allowed(self):
        book(self.ca, self.h["r101"], days(10), days(12))
        self.assertEqual(book(self.cb, self.h["r101"], days(12), days(14)).status_code, 201)

    def test_different_room_same_dates_allowed(self):
        book(self.ca, self.h["r101"], days(10), days(12))
        self.assertEqual(book(self.cb, self.h["r102"], days(10), days(12)).status_code, 201)

    def test_checkout_before_checkin_rejected(self):  # FR-018
        self.assertEqual(book(self.ca, self.h["r101"], days(12), days(10)).status_code, 400)
        self.assertEqual(book(self.ca, self.h["r101"], days(10), days(10)).status_code, 400)

    def test_past_checkin_rejected(self):
        self.assertEqual(book(self.ca, self.h["r101"], days(-2), days(1)).status_code, 400)

    def test_over_capacity_rejected(self):
        self.assertEqual(book(self.ca, self.h["r101"], days(5), days(6), guests=3).status_code, 400)

    def test_maintenance_room_cannot_be_booked(self):
        self.h["r101"].status = "MAINTENANCE"
        self.h["r101"].save()
        self.assertEqual(book(self.ca, self.h["r101"], days(5), days(6)).status_code, 400)

    def test_customer_cannot_see_others_reservations(self):  # NFR-032
        res = book(self.ca, self.h["r101"], days(5), days(6))
        rid = res.data["id"]
        self.assertEqual(self.cb.get(f"/api/reservations/{rid}/").status_code, 404)
        self.assertEqual(len(self.cb.get("/api/reservations/").data), 0)
        self.assertEqual(self.cb.post(f"/api/reservations/{rid}/cancel/").status_code, 404)

    def test_cancel_frees_room(self):  # FR-021
        rid = book(self.ca, self.h["r101"], days(5), days(7)).data["id"]
        self.assertEqual(self.ca.post(f"/api/reservations/{rid}/cancel/").status_code, 200)
        self.assertEqual(book(self.cb, self.h["r101"], days(5), days(7)).status_code, 201)

    def test_cancel_twice_rejected(self):
        rid = book(self.ca, self.h["r101"], days(5), days(7)).data["id"]
        self.ca.post(f"/api/reservations/{rid}/cancel/")
        self.assertEqual(self.ca.post(f"/api/reservations/{rid}/cancel/").status_code, 400)

    def test_availability_search_excludes_booked_rooms(self):  # AC-004
        book(self.ca, self.h["r101"], days(5), days(8))
        res = self.cb.get(f"/api/rooms/available/?check_in={days(6)}&check_out={days(7)}&guests=2")
        numbers = {r["number"] for r in res.data}
        self.assertNotIn("101", numbers)
        self.assertIn("102", numbers)
        self.assertIn("201", numbers)

    def test_availability_search_validates_input(self):
        self.assertEqual(self.cb.get("/api/rooms/available/").status_code, 400)
        self.assertEqual(self.cb.get(f"/api/rooms/available/?check_in=bad&check_out={days(3)}").status_code, 400)
        self.assertEqual(self.cb.get(f"/api/rooms/available/?check_in={days(2)}&check_out={days(3)}&category=abc").status_code, 400)


class FrontDeskTests(TestCase):
    def setUp(self):
        self.h = make_hotel()
        self.cust = make_user("alice")
        self.rec = make_user("rita", User.Role.RECEPTIONIST)
        self.mgr = make_user("mo", User.Role.MANAGER)

    def test_receptionist_books_for_customer(self):  # FR-017
        res = book(client_for(self.rec), self.h["r101"], days(3), days(4), customer=self.cust.id)
        self.assertEqual(res.status_code, 201)
        self.assertEqual(Reservation.objects.get(pk=res.data["id"]).user, self.cust)

    def test_customer_cannot_book_for_someone_else(self):
        other = make_user("zed")
        res = book(client_for(self.cust), self.h["r101"], days(3), days(4), customer=other.id)
        self.assertEqual(res.status_code, 403)

    def test_check_in_and_out_flow(self):  # FR-022, AC-006
        res = book(client_for(self.rec), self.h["r101"], days(0), days(1), customer=self.cust.id)
        rid = res.data["id"]
        self.assertEqual(client_for(self.cust).post(f"/api/reservations/{rid}/check-in/").status_code, 403)
        self.assertEqual(client_for(self.mgr).post(f"/api/reservations/{rid}/check-in/").status_code, 403)
        self.assertEqual(client_for(self.rec).post(f"/api/reservations/{rid}/check-out/").status_code, 400)
        self.assertEqual(client_for(self.rec).post(f"/api/reservations/{rid}/check-in/").data["status"], "CHECKED_IN")
        self.assertEqual(client_for(self.rec).post(f"/api/reservations/{rid}/check-out/").data["status"], "CHECKED_OUT")

    def test_cannot_check_in_before_date(self):
        rid = book(client_for(self.rec), self.h["r101"], days(3), days(4), customer=self.cust.id).data["id"]
        self.assertEqual(client_for(self.rec).post(f"/api/reservations/{rid}/check-in/").status_code, 400)

    def test_cannot_check_in_after_checkout_date(self):
        res = Reservation.objects.create(
            user=self.cust, room=self.h["r101"], check_in=days(-3), check_out=days(-1),
            guests=1, status=Reservation.Status.CONFIRMED, total_price=self.h["std"].base_price * 2)
        self.assertEqual(client_for(self.rec).post(f"/api/reservations/{res.id}/check-in/").status_code, 400)

    def test_checked_in_stay_still_blocks_room(self):
        rid = book(client_for(self.rec), self.h["r101"], days(0), days(2), customer=self.cust.id).data["id"]
        client_for(self.rec).post(f"/api/reservations/{rid}/check-in/")
        other = make_user("zed")
        self.assertEqual(book(client_for(other), self.h["r101"], days(1), days(2)).status_code, 400)


class RoomPermissionTests(TestCase):
    def setUp(self):
        self.h = make_hotel()

    def test_only_admin_can_create_rooms(self):  # FR-007, AC-003
        payload = {"number": "301", "category": self.h["std"].id, "floor": 3}
        self.assertEqual(client_for(make_user("c1")).post("/api/rooms/", payload, format="json").status_code, 403)
        self.assertEqual(client_for(make_user("r1", User.Role.RECEPTIONIST)).post("/api/rooms/", payload, format="json").status_code, 403)
        self.assertEqual(client_for(make_user("a1", User.Role.ADMIN)).post("/api/rooms/", payload, format="json").status_code, 201)

    def test_everyone_logged_in_can_list_rooms(self):
        self.assertEqual(len(client_for(make_user("c1")).get("/api/rooms/").data), 3)
