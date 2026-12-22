from rest_framework import mixins, permissions, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from accounts.permissions import IsFrontDesk

from . import services
from .models import Reservation
from .serializers import ReservationSerializer


class ReservationViewSet(mixins.CreateModelMixin, mixins.ListModelMixin,
                         mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = ReservationSerializer
    filterset_fields = ["status", "room", "user"]

    def get_queryset(self):
        qs = Reservation.objects.select_related("room__category", "user")
        user = self.request.user
        # Customers can only ever see their own reservations (NFR-032)
        return qs if user.is_staff_member else qs.filter(user=user)

    def get_permissions(self):
        if self.action in ("check_in", "check_out"):
            return [IsFrontDesk()]
        return [permissions.IsAuthenticated()]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        customer = request.user
        if "customer" in data:
            if not request.user.is_staff_member:
                raise PermissionDenied("Only staff can book on behalf of a customer.")
            customer = data["customer"]
        reservation = services.create_reservation(
            user=customer, room=data["room"], check_in=data["check_in"],
            check_out=data["check_out"], guests=data["guests"],
        )
        return Response(self.get_serializer(reservation).data, status=201)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        reservation = self.get_object()  # customers: 404 for someone else's booking
        return Response(self.get_serializer(services.cancel_reservation(reservation)).data)

    @action(detail=True, methods=["post"], url_path="check-in")
    def check_in(self, request, pk=None):
        return Response(self.get_serializer(services.check_in_guest(self.get_object())).data)

    @action(detail=True, methods=["post"], url_path="check-out")
    def check_out(self, request, pk=None):
        return Response(self.get_serializer(services.check_out_guest(self.get_object())).data)
