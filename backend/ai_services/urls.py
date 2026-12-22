from django.urls import path

from . import views

urlpatterns = [
    path("recommend/", views.RecommendView.as_view(), name="ai-recommend"),
    path("chat/", views.ChatView.as_view(), name="ai-chat"),
    path("revenue/forecast/", views.RevenueForecastView.as_view(), name="ai-revenue-forecast"),
    path("revenue/metrics/", views.RevenueMetricsView.as_view(), name="ai-revenue-metrics"),
    path("sentiment/predict/", views.SentimentPredictView.as_view(), name="ai-sentiment-predict"),
    path("sentiment/summary/", views.SentimentSummaryView.as_view(), name="ai-sentiment-summary"),
]
