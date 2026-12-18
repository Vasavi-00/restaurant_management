from django.utils import timezone

from notifications.models import Notification


def notify_user(user, event_type: str, title: str, message: str, order=None):
    """Create a persistent in-app notification for a platform user."""
    if user is None:
        return None
    return Notification.objects.create(
        user=user,
        order=order,
        event_type=event_type,
        title=title[:150],
        message=message,
    )


def notify_order_status(order, status_value: str):
    """Send customer notifications corresponding to an order lifecycle milestone."""
    order_no = order.order_number
    rest_name = order.restaurant.name

    event_map = {
        "PENDING": (
            Notification.EventType.ORDER_PLACED,
            f"Order {order_no} placed",
            f"Your order at {rest_name} has been placed and is awaiting confirmation.",
        ),
        "CONFIRMED": (
            Notification.EventType.ORDER_CONFIRMED,
            f"Order {order_no} accepted",
            f"{rest_name} has accepted your order.",
        ),
        "PREPARING": (
            Notification.EventType.ORDER_PREPARING,
            f"Preparing your food ({order_no})",
            f"{rest_name} is freshly preparing your dishes.",
        ),
        "READY_FOR_PICKUP": (
            Notification.EventType.ORDER_READY,
            f"Order {order_no} is ready for pickup",
            f"Your order at {rest_name} is packed and ready for pickup.",
        ),
        "DELIVERY_ASSIGNED": (
            Notification.EventType.DELIVERY_ASSIGNED,
            f"Delivery partner assigned ({order_no})",
            "A delivery partner has been assigned to pick up your order.",
        ),
        "PICKED_UP": (
            Notification.EventType.ORDER_PICKED_UP,
            f"Order {order_no} picked up",
            f"Your order has been picked up from {rest_name}.",
        ),
        "OUT_FOR_DELIVERY": (
            Notification.EventType.OUT_FOR_DELIVERY,
            f"Order {order_no} is out for delivery",
            "Your delivery partner is on the way to your delivery address.",
        ),
        "DELIVERED": (
            Notification.EventType.ORDER_DELIVERED,
            f"Order {order_no} delivered!",
            f"Enjoy your meal from {rest_name}! You can now rate your experience.",
        ),
        "CANCELLED": (
            Notification.EventType.ORDER_CANCELLED,
            f"Order {order_no} cancelled",
            "Your order was cancelled. Any eligible online payment refund has been initiated.",
        ),
        "REJECTED": (
            Notification.EventType.ORDER_REJECTED,
            f"Order {order_no} rejected by restaurant",
            f"{rest_name} could not fulfill your order. Any eligible payment refund has been initiated.",
        ),
        "FAILED": (
            Notification.EventType.ORDER_CANCELLED,
            f"Delivery issue on {order_no}",
            "There was an issue completing your delivery. Please contact Zestora Support.",
        ),
    }

    payload = event_map.get(status_value)
    if payload is None:
        return None
    event_type, title, msg = payload
    return notify_user(order.customer, event_type, title, msg, order=order)
