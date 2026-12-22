from rest_framework import serializers

from .models import Review


class ReviewSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = Review
        fields = ["id", "author", "reservation", "rating", "text", "sentiment",
                  "sentiment_confidence", "is_synthetic", "created_at"]
        read_only_fields = ["sentiment", "sentiment_confidence", "is_synthetic", "created_at"]

    def validate_text(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Review text cannot be empty.")
        return value

    def validate_reservation(self, value):
        user = self.context["request"].user
        if value is not None and value.user_id != user.id:
            raise serializers.ValidationError("You can only review your own stays.")
        return value
