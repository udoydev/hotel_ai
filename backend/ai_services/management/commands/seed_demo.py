import random
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User
from ai_services import sentiment, synthetic
from payments import services as pay
from reservations.models import Reservation
from reviews.models import Review
from rooms.models import Room, RoomCategory

DEMO_PASSWORD = "DemoPass#2026"


class Command(BaseCommand):
    help = "Create SYNTHETIC demo data: categories, rooms, users, reservations, payments, reviews."

    def handle(self, *args, **opts):
        rng = random.Random(42)
        cats = {}
        for name, price, cap, fac in [
            ("Standard", "3000", 2, ["wifi", "ac", "tv"]),
            ("Deluxe", "4800", 3, ["wifi", "ac", "tv", "minibar", "balcony"]),
            ("Suite", "9000", 4, ["wifi", "ac", "tv", "minibar", "balcony", "bathtub", "breakfast"]),
        ]:
            cats[name], _ = RoomCategory.objects.get_or_create(
                name=name, defaults={"base_price": Decimal(price), "capacity": cap, "facilities": fac,
                                     "description": f"{name} room (demo data)"})
        layout = [("Standard", 6), ("Deluxe", 4), ("Suite", 2)]
        n = 101
        for cat, count in layout:
            for _ in range(count):
                Room.objects.get_or_create(number=str(n), defaults={"category": cats[cat], "floor": n // 100})
                n += 1

        users = {}
        for username, role in [("admin1", "ADMIN"), ("manager1", "MANAGER"), ("reception1", "RECEPTIONIST"),
                               ("customer1", "CUSTOMER"), ("customer2", "CUSTOMER"), ("customer3", "CUSTOMER")]:
            u, created = User.objects.get_or_create(username=username, defaults={
                "role": role, "email": f"{username}@example.test", "is_staff": role == "ADMIN"})
            if created:
                u.set_password(DEMO_PASSWORD)
                u.save()
            users[username] = u

        if not Reservation.objects.exists():
            today = timezone.localdate()
            rooms = list(Room.objects.select_related("category"))
            customers = [users["customer1"], users["customer2"], users["customer3"]]
            created = 0
            for i in range(30):  # a month of past stays (written directly, bypassing 'no past dates' rule)
                room = rng.choice(rooms)
                ci = today - timedelta(days=rng.randint(5, 60))
                co = ci + timedelta(days=rng.randint(1, 4))
                from reservations.services import overlapping_reservations
                if overlapping_reservations(room.pk, ci, co).exists():
                    continue
                r = Reservation.objects.create(user=rng.choice(customers), room=room, check_in=ci, check_out=co,
                                               guests=1, status=Reservation.Status.CHECKED_OUT,
                                               total_price=room.category.base_price * (co - ci).days)
                pay.generate_invoice(r)
                pay.record_payment(reservation=r, amount=pay.balance(r)["total"], method="CASH",
                                   user=users["reception1"])
                created += 1
            self.stdout.write(f"Created {created} past reservations with invoices and payments.")

        if not Review.objects.exists():
            df = synthetic.synthetic_reviews(n=60, seed=7)
            for _, row in df.iterrows():
                res = sentiment.classify_text(row["text"])
                Review.objects.create(user=rng.choice([users["customer1"], users["customer2"]]),
                                      rating={"POSITIVE": 5, "NEUTRAL": 3, "NEGATIVE": 1}[row["label"]],
                                      text=row["text"], sentiment=res["label"],
                                      sentiment_confidence=res["confidence"], is_synthetic=True)
            self.stdout.write("Created 60 SYNTHETIC reviews (flagged is_synthetic).")
        self.stdout.write(self.style.SUCCESS(
            f"Demo data ready. Demo logins: admin1, manager1, reception1, customer1-3 / password: {DEMO_PASSWORD}"))
