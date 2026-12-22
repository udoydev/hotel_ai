from django.shortcuts import get_object_or_404
from rest_framework import mixins, permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsFrontDesk
from reservations.models import Reservation

from . import services
from .models import Payment
from .serializers import InvoiceSerializer, PaymentSerializer


class PaymentViewSet(mixins.CreateModelMixin, mixins.ListModelMixin,
                     mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = PaymentSerializer
    filterset_fields = ["reservation", "status", "method"]

    def get_queryset(self):
        qs = Payment.objects.select_related("reservation")
        user = self.request.user
        return qs if user.is_staff_member else qs.filter(reservation__user=user)

    def get_permissions(self):
        if self.action in ("create", "refund"):
            return [IsFrontDesk()]
        return [permissions.IsAuthenticated()]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        payment = services.record_payment(reservation=d["reservation"], amount=d["amount"],
                                          method=d.get("method", Payment.Method.CASH),
                                          user=request.user, reference=d.get("reference", ""))
        return Response(self.get_serializer(payment).data, status=201)

    @action(detail=True, methods=["post"])
    def refund(self, request, pk=None):
        return Response(self.get_serializer(services.refund_payment(self.get_object())).data)


class ReservationInvoiceView(APIView):
    """GET: owner or staff can view the invoice. POST: front desk generates it."""

    def get_reservation(self, request, pk):
        qs = Reservation.objects.select_related("user", "room")
        if not request.user.is_staff_member:
            qs = qs.filter(user=request.user)
        return get_object_or_404(qs, pk=pk)

    def get(self, request, pk):
        reservation = self.get_reservation(request, pk)
        invoice = getattr(reservation, "invoice", None)
        if invoice is None:
            return Response({"detail": "No invoice has been generated yet."}, status=404)
        data = InvoiceSerializer(invoice).data
        data["balance"] = services.balance(reservation)
        return Response(data)

    def post(self, request, pk):
        if not IsFrontDesk().has_permission(request, self):
            return Response({"detail": "You do not have permission to perform this action."}, status=403)
        reservation = self.get_reservation(request, pk)
        invoice = services.generate_invoice(reservation)
        data = InvoiceSerializer(invoice).data
        data["balance"] = services.balance(reservation)
        return Response(data, status=201)
