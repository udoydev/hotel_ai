from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class HotelUserManager(UserManager):
    """`python manage.py createsuperuser` must produce a user the React app treats as an administrator.
    Without this, a superuser gets the default role CUSTOMER and sees only guest pages."""

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault("role", "ADMIN")
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    objects = HotelUserManager()

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Administrator"
        MANAGER = "MANAGER", "Hotel Manager"
        RECEPTIONIST = "RECEPTIONIST", "Receptionist"
        CUSTOMER = "CUSTOMER", "Customer"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CUSTOMER)
    phone_number = models.CharField(max_length=20, blank=True)
    preferences = models.JSONField(default=dict, blank=True)  # e.g. {"room_type": "Deluxe"}

    @property
    def is_staff_member(self):
        return self.role in (self.Role.ADMIN, self.Role.MANAGER, self.Role.RECEPTIONIST)

    def __str__(self):
        return f"{self.username} ({self.role})"
