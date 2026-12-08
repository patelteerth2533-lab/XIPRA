from rest_framework.permissions import BasePermission


def get_role_code(user) -> str:
    if not user or not user.is_authenticated:
        return ""
    if user.is_superuser:
        return "SUPER_ADMIN"
    role = getattr(user, "role", None)
    return role.code if role else "NORMAL_USER"


class IsVerifiedActiveUser(BasePermission):
    message = "Your account must be active and email-verified."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.account_status == "ACTIVE"
            and user.is_email_verified
            and user.deleted_at is None
        )


class IsAdminUserRole(BasePermission):
    message = "Administrator privileges are required."

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.account_status == "ACTIVE"
            and get_role_code(request.user) in ("ADMIN", "SUPER_ADMIN")
        )


class IsSuperAdminRole(BasePermission):
    message = "Super Administrator privileges are required."

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.account_status == "ACTIVE"
            and get_role_code(request.user) == "SUPER_ADMIN"
        )


class IsOwnerOrAdmin(BasePermission):
    message = "You do not have permission to access this resource."

    def has_object_permission(self, request, view, obj):
        if get_role_code(request.user) in ("ADMIN", "SUPER_ADMIN"):
            return True
        owner = getattr(obj, "user", None) or getattr(obj, "owner_user", None)
        if owner is not None:
            return owner.id == request.user.id
        return obj == request.user
