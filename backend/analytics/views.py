from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, Sum
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsStaffMember
from payments.models import Payment
from reservations.models import Reservation
from reviews.models import Review
from rooms.models import Room


class DashboardView(APIView):
    permission_classes = [IsStaffMember]

    def get(self, request):
        today = timezone.localdate()
        in_service = Room.objects.filter(status=Room.Status.AVAILABLE).count()
        occupied = Reservation.objects.filter(
            status__in=Reservation.BLOCKING,
            room__status=Room.Status.AVAILABLE,
            check_in__lte=today,
            check_out__gt=today,
        ).values("room").distinct().count()
        by_status = dict(Reservation.objects.values_list("status").annotate(n=Count("id")))
        revenue = Payment.objects.filter(status=Payment.Status.PAID).aggregate(s=Sum("amount"))["s"] or Decimal("0")
        # Plain datetime comparison: the `__date` lookup needs MySQL time-zone tables when TIME_ZONE is not UTC.
        last_30_start = timezone.now() - timedelta(days=30)
        revenue_30 = Payment.objects.filter(status=Payment.Status.PAID, created_at__gte=last_30_start) \
            .aggregate(s=Sum("amount"))["s"] or Decimal("0")
        by_method = {m: str(Decimal(v).quantize(Decimal("0.01"))) for m, v in Payment.objects.filter(status=Payment.Status.PAID)
                     .values_list("method").annotate(s=Sum("amount"))}
        sentiment = dict(Review.objects.values_list("sentiment").annotate(n=Count("id")))
        return Response({
            "date": today,
            "rooms_total": Room.objects.count(),
            "rooms_in_service": in_service,
            "rooms_occupied_today": occupied,
            "rooms_free_today": max(in_service - occupied, 0),
            "occupancy_rate_today": round(occupied / in_service, 3) if in_service else 0,
            # All of today's arrivals/departures, whether or not reception has processed them yet,
            # so the numbers do not drop to zero as guests are checked in or out.
            "arrivals_today": Reservation.objects.filter(
                status__in=[Reservation.Status.CONFIRMED, Reservation.Status.CHECKED_IN, Reservation.Status.CHECKED_OUT],
                check_in=today).count(),
            "departures_today": Reservation.objects.filter(
                status__in=[Reservation.Status.CHECKED_IN, Reservation.Status.CHECKED_OUT], check_out=today).count(),
            "reservations_by_status": by_status,
            "revenue_recorded_total": revenue,
            "revenue_recorded_last_30_days": revenue_30,
            "revenue_by_payment_method": by_method,
            "review_sentiment_counts": sentiment,
        })
