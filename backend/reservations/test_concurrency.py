"""Concurrency test for double booking (NFR: data integrity under parallel requests).

Many threads try to book the same room for overlapping dates at the same instant.
create_reservation() locks the room row with SELECT ... FOR UPDATE inside a transaction,
so exactly one booking must succeed and every other request must be rejected.

SQLite has no row-level locks (it locks the whole database file), so this test only runs on
a server database such as MySQL. Run it with DB_ENGINE=mysql in backend/.env.
"""
import threading
from unittest import skipIf

from django.db import connection, connections
from django.test import TransactionTestCase
from rest_framework.exceptions import ValidationError

from core.testing import days, make_hotel, make_user
from reservations.models import Reservation
from reservations.services import create_reservation

THREADS = 10


@skipIf(connection.vendor == "sqlite", "Row-level locking needs MySQL (SQLite locks the whole file).")
class ConcurrentDoubleBookingTests(TransactionTestCase):
    def setUp(self):
        self.h = make_hotel()
        self.users = [make_user(f"racer{i}") for i in range(THREADS)]

    def _race(self, ranges):
        """Start one thread per (user, check_in, check_out) and release them together."""
        room = self.h["r101"]
        barrier = threading.Barrier(len(ranges))
        results, lock = [], threading.Lock()

        def worker(user, ci, co):
            try:
                barrier.wait()
                create_reservation(user=user, room=room, check_in=ci, check_out=co, guests=1)
                outcome = "ok"
            except ValidationError:
                outcome = "rejected"
            except Exception as exc:  # deadlocks or lock timeouts would show up here
                outcome = f"error: {exc!r}"
            finally:
                connections.close_all()
            with lock:
                results.append(outcome)

        threads = [threading.Thread(target=worker, args=args) for args in ranges]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=60)
        return results

    def test_same_dates_only_one_booking_wins(self):
        results = self._race([(u, days(10), days(12)) for u in self.users])
        self.assertEqual(results.count("ok"), 1, results)
        self.assertEqual(results.count("rejected"), THREADS - 1, results)
        self.assertEqual(Reservation.objects.filter(room=self.h["r101"]).count(), 1)

    def test_overlapping_ranges_never_double_book(self):
        # Each range overlaps its neighbours by one night, so any two accepted bookings
        # must not overlap each other.
        ranges = [(u, days(10 + i), days(12 + i)) for i, u in enumerate(self.users)]
        results = self._race(ranges)
        self.assertFalse([r for r in results if r.startswith("error")], results)
        booked = list(Reservation.objects.filter(room=self.h["r101"]).order_by("check_in"))
        self.assertGreaterEqual(len(booked), 1)
        for a, b in zip(booked, booked[1:]):
            self.assertLessEqual(a.check_out, b.check_in, f"double booking: {a} / {b}")
