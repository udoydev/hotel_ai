from django.test import TestCase

from accounts.models import User
from core.testing import client_for, days, make_hotel, make_user
from reservations import services as rs


class DashboardTests(TestCase):
    def test_dashboard_counts(self):  # FR-028..FR-031
        h = make_hotel()
        cust = make_user("alice")
        rs.create_reservation(user=cust, room=h["r101"], check_in=days(0), check_out=days(2), guests=1)
        data = client_for(make_user("rita", User.Role.RECEPTIONIST)).get("/api/analytics/dashboard/").data
        self.assertEqual(data["rooms_total"], 3)
        self.assertEqual(data["rooms_occupied_today"], 1)
        self.assertEqual(data["rooms_free_today"], 2)
        self.assertEqual(data["arrivals_today"], 1)

    def test_checked_in_guest_still_counts_as_todays_arrival(self):
        h = make_hotel()
        res = rs.create_reservation(user=make_user("alice"), room=h["r101"], check_in=days(0), check_out=days(2), guests=1)
        rs.check_in_guest(res)
        data = client_for(make_user("rita", User.Role.RECEPTIONIST)).get("/api/analytics/dashboard/").data
        self.assertEqual(data["arrivals_today"], 1)

    def test_maintenance_room_does_not_push_occupancy_above_100_percent(self):
        h = make_hotel()
        rs.create_reservation(user=make_user("alice"), room=h["r101"], check_in=days(0), check_out=days(2), guests=1)
        for r in (h["r101"], h["r102"], h["r201"]):
            r.status = "MAINTENANCE"
            r.save()
        data = client_for(make_user("rita", User.Role.RECEPTIONIST)).get("/api/analytics/dashboard/").data
        self.assertEqual(data["rooms_occupied_today"], 0)
        self.assertEqual(data["occupancy_rate_today"], 0)
