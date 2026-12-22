"""Shared helpers for tests."""
from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from rooms.models import Room, RoomCategory

PASSWORD = "S3cure-Test-Pass!"


def make_user(username, role=User.Role.CUSTOMER):
    return User.objects.create_user(username=username, password=PASSWORD, role=role, email=f"{username}@example.test")


def client_for(user):
    c = APIClient()
    c.force_authenticate(user=user)
    return c


def make_hotel():
    std = RoomCategory.objects.create(name="Standard", base_price=Decimal("3000"), capacity=2,
                                      facilities=["wifi", "ac"])
    dlx = RoomCategory.objects.create(name="Deluxe", base_price=Decimal("5000"), capacity=3,
                                      facilities=["wifi", "ac", "balcony"])
    r101 = Room.objects.create(number="101", category=std)
    r102 = Room.objects.create(number="102", category=std)
    r201 = Room.objects.create(number="201", category=dlx)
    return {"std": std, "dlx": dlx, "r101": r101, "r102": r102, "r201": r201}


def days(n):
    return timezone.localdate() + timedelta(days=n)
