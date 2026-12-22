
import math

from django.db.models import Count
from rest_framework import permissions
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from sklearn.feature_extraction.text import CountVectorizer

from accounts.permissions import IsManagerOrAdmin
from reservations.services import parse_date, validate_dates
from reviews.models import Review

from . import chatbot, recommender, revenue, sentiment


class RecommendView(APIView):
    """POST /api/ai/recommend/ - ranked rooms that are verified available."""

    def post(self, request):
        d = request.data
        if not isinstance(d, dict):
            raise ValidationError({"detail": "Expected a JSON object."})
        ci, co = parse_date(d.get("check_in"), "check_in"), parse_date(d.get("check_out"), "check_out")
        validate_dates(ci, co)
        try:
            guests = int(d.get("guests", 1))
            budget = float(d["budget"]) if d.get("budget") not in (None, "") else None
        except (TypeError, ValueError):
            raise ValidationError({"detail": "guests and budget must be numbers."})
        if guests < 1:
            raise ValidationError({"guests": "Must be at least 1."})
        if budget is not None and (not math.isfinite(budget) or budget <= 0):
            raise ValidationError({"budget": "Must be a positive number."})
        raw_type = d.get("room_type")
        if raw_type not in (None, "") and not isinstance(raw_type, str):
            raise ValidationError({"room_type": "Must be text."})
        facilities = d.get("facilities") or []
        if isinstance(facilities, str):
            facilities = [f for f in facilities.split(",")]
        elif not isinstance(facilities, list) or not all(isinstance(f, str) for f in facilities):
            raise ValidationError({"facilities": "Must be a comma-separated string or list of strings."})
        results = recommender.recommend(check_in=ci, check_out=co, guests=guests, budget=budget,
                                        room_type=raw_type or None, facilities=facilities,
                                        user=request.user)
        return Response({"weights": recommender.WEIGHTS, "results": results})


class ChatView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "chatbot"

    def post(self, request):
        if not isinstance(request.data, dict):
            raise ValidationError({"detail": "Expected a JSON object."})
        msg = request.data.get("message", "")
        history = request.data.get("history")
        if history is not None and not isinstance(history, list):
            history = None
        out = chatbot.handle_message(request.user, msg, history)
        return Response(out)


class RevenueForecastView(APIView):
    permission_classes = [IsManagerOrAdmin]

    def get(self, request):
        try:
            days = int(request.query_params.get("days", 14))
        except ValueError:
            raise ValidationError({"days": "Must be a whole number."})
        if not 1 <= days <= 30:
            raise ValidationError({"days": "Choose between 1 and 30 days."})
        artifact = revenue.load_artifact()
        if artifact is None:
            return Response({"detail": "Revenue model is not trained yet. Run: python manage.py train_revenue --csv <file>"},
                            status=503)
        return Response({"model": artifact["model_name"], "history_ends": artifact["last_date"],
                         "data_source": artifact["metrics"]["data_source"],
                         "forecast": revenue.forecast(artifact, days),
                         "disclaimer": "Experimental estimate; units are those of the training data."})


class RevenueMetricsView(APIView):
    permission_classes = [IsManagerOrAdmin]

    def get(self, request):
        m = revenue.load_metrics()
        return Response(m if m else {"detail": "No metrics yet. Train the model first."}, status=200 if m else 404)


class SentimentPredictView(APIView):
    def post(self, request):
        if not isinstance(request.data, dict):
            raise ValidationError({"detail": "Expected a JSON object."})
        return Response(sentiment.classify_text(request.data.get("text", "")))


class SentimentSummaryView(APIView):
    permission_classes = [IsManagerOrAdmin]

    def get(self, request):
        counts = dict(Review.objects.values_list("sentiment").annotate(n=Count("id")))
        classified = {k: counts.get(k, 0) for k in ("POSITIVE", "NEUTRAL", "NEGATIVE")}
        total = sum(classified.values())
        pct = {k: round(100 * v / total, 1) if total else 0 for k, v in classified.items()}
        negatives = list(Review.objects.filter(sentiment="NEGATIVE").values_list("text", flat=True))
        terms = []
        if len(negatives) >= 3:
            try:
                cv = CountVectorizer(stop_words="english", ngram_range=(1, 2), min_df=2)
                matrix = cv.fit_transform(negatives)
                freq = matrix.sum(axis=0).A1
                terms = [{"term": t, "count": int(c)} for t, c in
                         sorted(zip(cv.get_feature_names_out(), freq), key=lambda x: -x[1])[:8]]
            except ValueError:
                terms = []
        return Response({"counts": classified, "percentages": pct, "total_classified": total,
                         "not_analysed": counts.get("UNCLASSIFIED", 0),
                         "common_complaint_terms": terms, "model_metrics": sentiment.load_metrics()})
