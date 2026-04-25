from rest_framework.permissions import BasePermission


class IsAdminUser(BasePermission):
    message = 'Se requiere rol de administrador.'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_admin
        )
