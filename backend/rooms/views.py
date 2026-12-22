from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from accounts.permissions import IsAdmin
from reservations.services import available_rooms, parse_search_params

from .models import Room, RoomCategory
from .serializers import RoomCategorySerializer, RoomSerializer


class AdminWriteOrReadOnly(permissions.BasePermission):
    """Anyone logged in can read; only admins can create/update/delete."""

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return bool(request.user and request.user.is_authenticated)
        return IsAdmin().has_permission(request, view)


class RoomCategoryViewSet(viewsets.ModelViewSet):
    queryset = RoomCategory.objects.all()
    serializer_class = RoomCategorySerializer
    permission_classes = [AdminWriteOrReadOnly]


class RoomViewSet(viewsets.ModelViewSet):
    queryset = Room.objects.select_related("category").all()
    serializer_class = RoomSerializer
    permission_classes = [AdminWriteOrReadOnly]
    filterset_fields = ["category", "status", "floor"]

    @action(detail=False, methods=["get"])
    def available(self, request):
        """GET /api/rooms/available/?check_in=YYYY-MM-DD&check_out=YYYY-MM-DD&guests=2&category=1"""
        params = parse_search_params(request.query_params)
        rooms = available_rooms(**params)
        return Response(RoomSerializer(rooms, many=True).data)
