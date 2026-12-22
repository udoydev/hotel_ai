from rest_framework.permissions import BasePermission

from .models import User

R = User.Role


def _has_role(user, roles):
    return bool(user and user.is_authenticated and user.role in roles)


class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        return _has_role(request.user, [R.ADMIN])


class IsManagerOrAdmin(BasePermission):
    def has_permission(self, request, view):
        return _has_role(request.user, [R.ADMIN, R.MANAGER])


class IsStaffMember(BasePermission):
    """Admin, manager or receptionist."""

    def has_permission(self, request, view):
        return _has_role(request.user, [R.ADMIN, R.MANAGER, R.RECEPTIONIST])


class IsFrontDesk(BasePermission):
    """Roles allowed to check guests in/out and record payments."""

    def has_permission(self, request, view):
        return _has_role(request.user, [R.ADMIN, R.RECEPTIONIST])
