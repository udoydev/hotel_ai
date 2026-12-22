from rest_framework import mixins, viewsets

from ai_services.sentiment import classify_text

from .models import Review
from .serializers import ReviewSerializer


class ReviewViewSet(mixins.CreateModelMixin, mixins.ListModelMixin,
                    mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = ReviewSerializer
    filterset_fields = ["sentiment", "rating"]

    def get_queryset(self):
        qs = Review.objects.select_related("user")
        user = self.request.user
        return qs if user.is_staff_member else qs.filter(user=user)

    def perform_create(self, serializer):
        text = serializer.validated_data["text"]
        result = classify_text(text)  # never raises; returns UNCLASSIFIED if the model is missing
        serializer.save(user=self.request.user, sentiment=result["label"],
                        sentiment_confidence=result["confidence"])
