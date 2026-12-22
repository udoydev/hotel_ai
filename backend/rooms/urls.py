from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import RoomCategoryViewSet, RoomViewSet

router = DefaultRouter()
router.register("room-categories", RoomCategoryViewSet, basename="room-categories")
router.register("rooms", RoomViewSet, basename="rooms")

urlpatterns = [path("", include(router.urls))]
