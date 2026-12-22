from django.db.models import Q
from rest_framework import generics, permissions, viewsets
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from .models import User
from .permissions import IsAdmin, IsStaffMember
from .serializers import AdminUserSerializer, RegisterSerializer, UserSerializer


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "register"


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class UserAdminViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all().order_by("id")
    serializer_class = AdminUserSerializer
    permission_classes = [IsAdmin]
    filterset_fields = ["role", "is_active"]


class CustomerLookupView(generics.ListAPIView):
    """Staff-only, read-only list of customers (for booking on a guest's behalf). ?search=<text>"""
    permission_classes = [IsStaffMember]
    pagination_class = None

    def get_queryset(self):
        qs = User.objects.filter(role=User.Role.CUSTOMER, is_active=True).order_by("username")
        q = self.request.query_params.get("search", "").strip()
        if q:
            qs = qs.filter(Q(username__icontains=q) | Q(last_name__icontains=q) | Q(first_name__icontains=q))
        return qs[:50]

    def list(self, request, *args, **kwargs):
        data = [{"id": u.id, "username": u.username, "name": f"{u.first_name} {u.last_name}".strip()}
                for u in self.get_queryset()]
        return Response(data)
