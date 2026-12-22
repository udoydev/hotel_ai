from django.conf import settings
from django.db import models
from django.db.models import F, Q


class Reservation(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = "CONFIRMED", "Confirmed"
        CHECKED_IN = "CHECKED_IN", "Checked in"
        CHECKED_OUT = "CHECKED_OUT", "Checked out"
        CANCELLED = "CANCELLED", "Cancelled"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="reservations")
    room = models.ForeignKey("rooms.Room", on_delete=models.PROTECT, related_name="reservations")
    check_in = models.DateField()
    check_out = models.DateField()
    guests = models.PositiveSmallIntegerField(default=1)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.CONFIRMED)
    total_price = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Statuses that occupy the room and therefore block other bookings
    BLOCKING = (Status.CONFIRMED, Status.CHECKED_IN)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=Q(check_out__gt=F("check_in")), name="reservation_checkout_after_checkin"),
        ]
        indexes = [models.Index(fields=["room", "check_in", "check_out"])]

    @property
    def nights(self):
        return (self.check_out - self.check_in).days

    def __str__(self):
        return f"#{self.pk} {self.room} {self.check_in}->{self.check_out} [{self.status}]"
