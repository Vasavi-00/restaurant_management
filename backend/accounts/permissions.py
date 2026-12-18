from rest_framework.permissions import BasePermission


class HasRolePermission(BasePermission):
    """Base permission class that checks whether the authenticated user holds an allowed role."""

    allowed_roles: tuple[str, ...] = ()
    allow_superuser: bool = False

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if self.allow_superuser and user.is_superuser:
            return True
        return user.role in self.allowed_roles


class IsAdminRole(HasRolePermission):
    """Allows access only to Platform Admin users (or Django superusers)."""

    allowed_roles = ("ADMIN",)
    allow_superuser = True


class IsRestaurantPartnerRole(HasRolePermission):
    """Allows access only to Restaurant Partner users."""

    allowed_roles = ("RESTAURANT",)


class IsRestaurantOwner(BasePermission):
    """Object-level permission restricting Restaurant Partners to their own restaurant & resources."""

    message = "You do not have permission to access or modify another restaurant's data."

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser or user.role == "ADMIN":
            return True
        if user.role != "RESTAURANT":
            return False
        if hasattr(obj, "owner_id"):
            return obj.owner_id == user.id
        if hasattr(obj, "restaurant") and obj.restaurant is not None:
            return obj.restaurant.owner_id == user.id
        return False


class IsDeliveryRole(HasRolePermission):
    """Allows access only to Delivery Partner users."""

    allowed_roles = ("DELIVERY",)


class IsCustomerRole(HasRolePermission):
    """Allows access only to Customer users."""

    allowed_roles = ("CUSTOMER",)
