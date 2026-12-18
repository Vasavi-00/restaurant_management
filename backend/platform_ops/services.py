from decimal import Decimal, ROUND_HALF_UP
from django.db.models import Avg, Count

from .models import AuditLog


def get_client_ip(request):
    if request is None:
        return None
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_admin_action(
    actor,
    action: str,
    target_type: str,
    target_id,
    description: str,
    metadata: dict | None = None,
    request=None,
):
    """Record an administrative action in the immutable AuditLog table."""
    return AuditLog.objects.create(
        actor=actor,
        action=action,
        target_type=target_type,
        target_id=str(target_id) if target_id is not None else "",
        description=description,
        metadata=metadata or {},
        ip_address=get_client_ip(request),
    )


def recalculate_restaurant_rating(restaurant):
    """Recalculate genuine average rating excluding hidden/moderated reviews."""
    from reviews.models import Review

    stats = Review.objects.filter(restaurant=restaurant, is_hidden=False).aggregate(
        avg=Avg("rating"), count=Count("id")
    )
    avg_rating = Decimal(str(stats["avg"] or 0)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    restaurant.rating = avg_rating
    restaurant.total_ratings = stats["count"] or 0
    restaurant.save(update_fields=["rating", "total_ratings"])
    return restaurant
