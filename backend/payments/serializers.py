from rest_framework import serializers

from reservations.models import Reservation

from .models import Invoice, Payment


class PaymentSerializer(serializers.ModelSerializer):
    reservation = serializers.PrimaryKeyRelatedField(queryset=Reservation.objects.all())

    class Meta:
        model = Payment
        fields = ["id", "reservation", "amount", "method", "status", "reference", "created_at"]
        read_only_fields = ["status", "created_at"]


class InvoiceSerializer(serializers.ModelSerializer):
    reservation_id = serializers.IntegerField(read_only=True)
    guest = serializers.CharField(source="reservation.user.username", read_only=True)
    room = serializers.CharField(source="reservation.room.number", read_only=True)
    check_in = serializers.DateField(source="reservation.check_in", read_only=True)
    check_out = serializers.DateField(source="reservation.check_out", read_only=True)

    class Meta:
        model = Invoice
        fields = ["number", "reservation_id", "guest", "room", "check_in", "check_out",
                  "subtotal", "tax", "total", "issued_at"]
