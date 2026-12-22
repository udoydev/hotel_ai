from rest_framework import serializers

from .models import Room, RoomCategory


class RoomCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = RoomCategory
        fields = ["id", "name", "description", "base_price", "capacity", "facilities"]

    def validate_facilities(self, value):
        if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
            raise serializers.ValidationError("Facilities must be a list of text values.")
        return [x.strip().lower() for x in value if x.strip()]


class RoomSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    price_per_night = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    capacity = serializers.IntegerField(source="category.capacity", read_only=True)
    facilities = serializers.ListField(source="category.facilities", read_only=True)

    class Meta:
        model = Room
        fields = ["id", "number", "category", "category_name", "floor", "status", "notes",
                  "price_per_night", "capacity", "facilities"]
