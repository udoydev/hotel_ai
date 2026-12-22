from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import PaymentViewSet, ReservationInvoiceView

router = DefaultRouter()
router.register("payments", PaymentViewSet, basename="payments")

urlpatterns = [
    path("reservations/<int:pk>/invoice/", ReservationInvoiceView.as_view(), name="reservation-invoice"),
    path("", include(router.urls)),
]
