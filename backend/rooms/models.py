from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class RoomCategory(models.Model):
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    base_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    capacity = models.PositiveSmallIntegerField(default=2)
    facilities = models.JSONField(default=list, blank=True)  # e.g. ["wifi", "ac", "tv"]

    class Meta:
        verbose_name_plural = "room categories"
        ordering = ["base_price"]

    def __str__(self):
        return self.name


class Room(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "In service"
        MAINTENANCE = "MAINTENANCE", "Under maintenance"

    number = models.CharField(max_length=10, unique=True)
    category = models.ForeignKey(RoomCategory, on_delete=models.PROTECT, related_name="rooms")
    floor = models.PositiveSmallIntegerField(default=1)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE)
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["number"]

    @property
    def price_per_night(self):
        return self.category.base_price

    def __str__(self):
        return f"Room {self.number} ({self.category.name})"
