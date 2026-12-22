from rest_framework import serializers

from accounts.models import User
from rooms.models import Room

from .models import Reservation


class ReservationSerializer(serializers.ModelSerializer):
    room_number = serializers.CharField(source="room.number", read_only=True)
    category_name = serializers.CharField(source="room.category.name", read_only=True)
    customer_name = serializers.CharField(source="user.username", read_only=True)
    nights = serializers.IntegerField(read_only=True)
    room = serializers.PrimaryKeyRelatedField(queryset=Room.objects.all())
    customer = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role=User.Role.CUSTOMER, is_active=True), write_only=True, required=False,
        help_text="Staff only: book on behalf of this customer.",
    )

    class Meta:
        model = Reservation
        fields = ["id", "customer", "customer_name", "room", "room_number", "category_name",
                  "check_in", "check_out", "guests", "status", "total_price", "nights", "created_at"]
        read_only_fields = ["status", "total_price", "created_at"]
