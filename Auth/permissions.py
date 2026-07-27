from rest_framework.permissions import BasePermission


class IsAdmin(BasePermission):
    """Grants access to role='admin' users, or Django superusers (e.g. one
    created via createsuperuser, which doesn't set `role`)."""

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and (user.role == 'admin' or user.is_superuser))
