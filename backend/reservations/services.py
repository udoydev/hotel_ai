"""Booking business rules. Every reservation change goes through this module -
the chatbot, the recommender and the API all rely on these same functions."""
from datetime import date, datetime

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from rooms.models import Room

from .models import Reservation

MAX_STAY_NIGHTS = 30


def parse_date(value, field):
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(str(value), "%Y-%m-%d").date()
    except (TypeError, ValueError):
        raise ValidationError({field: "Use the format YYYY-MM-DD."})


def validate_dates(check_in, check_out, allow_past=False):
    if check_out <= check_in:
        raise ValidationError({"check_out": "Check-out must be after check-in."})
    if not allow_past and check_in < timezone.localdate():
        raise ValidationError({"check_in": "Check-in cannot be in the past."})
    if (check_out - check_in).days > MAX_STAY_NIGHTS:
        raise ValidationError({"check_out": f"Stays are limited to {MAX_STAY_NIGHTS} nights."})


def parse_search_params(params):
    """Turn query parameters into validated kwargs for available_rooms()."""
    if not params.get("check_in") or not params.get("check_out"):
        raise ValidationError({"detail": "check_in and check_out are required."})
    check_in = parse_date(params["check_in"], "check_in")
    check_out = parse_date(params["check_out"], "check_out")
    validate_dates(check_in, check_out)
    out = {"check_in": check_in, "check_out": check_out}
    if params.get("guests"):
        try:
            out["guests"] = int(params["guests"])
        except ValueError:
            raise ValidationError({"guests": "Must be a whole number."})
        if out["guests"] < 1:
            raise ValidationError({"guests": "Must be at least 1."})
    if params.get("category"):
        try:
            category_id = int(params["category"])
        except (TypeError, ValueError):
            raise ValidationError({"category": "Must be a whole number."})
        if category_id < 1:
            raise ValidationError({"category": "Must be at least 1."})
        out["category_id"] = category_id
    return out


def overlapping_reservations(room_id, check_in, check_out, exclude_id=None):
    """Two stays overlap when ExistingStart < NewEnd AND ExistingEnd > NewStart.
    Back-to-back stays (one checks out the day the next checks in) do NOT overlap."""
    qs = Reservation.objects.filter(
        room_id=room_id,
        status__in=Reservation.BLOCKING,
        check_in__lt=check_out,
        check_out__gt=check_in,
    )
    if exclude_id:
        qs = qs.exclude(pk=exclude_id)
    return qs


def available_rooms(check_in, check_out, guests=None, category_id=None):
    rooms = Room.objects.select_related("category").filter(status=Room.Status.AVAILABLE)
    if guests:
        rooms = rooms.filter(category__capacity__gte=guests)
    if category_id:
        rooms = rooms.filter(category_id=category_id)
    busy = Reservation.objects.filter(
        status__in=Reservation.BLOCKING, check_in__lt=check_out, check_out__gt=check_in
    ).values_list("room_id", flat=True)
    return rooms.exclude(pk__in=busy).order_by("category__base_price", "number")


@transaction.atomic
def create_reservation(*, user, room, check_in, check_out, guests):
    validate_dates(check_in, check_out)
    # Lock the room row so two simultaneous requests for the same room are processed one after another.
    room = Room.objects.select_for_update().select_related("category").get(pk=room.pk)
    if room.status != Room.Status.AVAILABLE:
        raise ValidationError({"room": "This room is not in service."})
    if guests < 1 or guests > room.category.capacity:
        raise ValidationError({"guests": f"This room holds 1 to {room.category.capacity} guests."})
    if overlapping_reservations(room.pk, check_in, check_out).exists():
        raise ValidationError({"room": "This room is already booked for part of the selected dates."})
    nights = (check_out - check_in).days
    return Reservation.objects.create(
        user=user, room=room, check_in=check_in, check_out=check_out, guests=guests,
        status=Reservation.Status.CONFIRMED, total_price=room.category.base_price * nights,
    )


@transaction.atomic
def cancel_reservation(reservation):
    reservation = Reservation.objects.select_for_update().get(pk=reservation.pk)
    if reservation.status != Reservation.Status.CONFIRMED:
        raise ValidationError({"status": "Only confirmed reservations can be cancelled."})
    reservation.status = Reservation.Status.CANCELLED
    reservation.save(update_fields=["status", "updated_at"])
    return reservation


@transaction.atomic
def check_in_guest(reservation):
    reservation = Reservation.objects.select_for_update().get(pk=reservation.pk)
    if reservation.status != Reservation.Status.CONFIRMED:
        raise ValidationError({"status": "Only confirmed reservations can be checked in."})
    if timezone.localdate() < reservation.check_in:
        raise ValidationError({"status": "Guests cannot check in before the check-in date."})
    if timezone.localdate() >= reservation.check_out:
        raise ValidationError({"status": "Guests cannot check in on or after the check-out date."})
    reservation.status = Reservation.Status.CHECKED_IN
    reservation.save(update_fields=["status", "updated_at"])
    return reservation


@transaction.atomic
def check_out_guest(reservation):
    reservation = Reservation.objects.select_for_update().get(pk=reservation.pk)
    if reservation.status != Reservation.Status.CHECKED_IN:
        raise ValidationError({"status": "Only checked-in guests can be checked out."})
    reservation.status = Reservation.Status.CHECKED_OUT
    reservation.save(update_fields=["status", "updated_at"])
    return reservation
