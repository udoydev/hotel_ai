from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Review(models.Model):
    class Sentiment(models.TextChoices):
        POSITIVE = "POSITIVE", "Positive"
        NEGATIVE = "NEGATIVE", "Negative"
        NEUTRAL = "NEUTRAL", "Neutral"
        UNCLASSIFIED = "UNCLASSIFIED", "Not analysed"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews")
    reservation = models.ForeignKey("reservations.Reservation", null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name="reviews")
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    text = models.TextField(max_length=2000)
    sentiment = models.CharField(max_length=15, choices=Sentiment.choices, default=Sentiment.UNCLASSIFIED)
    sentiment_confidence = models.FloatField(null=True, blank=True)
    is_synthetic = models.BooleanField(default=False)  # NFR-011: keep demo data distinguishable
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
