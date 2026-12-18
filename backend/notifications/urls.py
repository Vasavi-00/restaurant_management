from django.urls import path

from .views import (
    AdminBroadcastNotificationView,
    NotificationListView,
    NotificationMarkAllReadView,
    NotificationMarkReadView,
)


urlpatterns = [
    path("", NotificationListView.as_view(), name="notification_list"),
    path(
        "<int:pk>/read/",
        NotificationMarkReadView.as_view(),
        name="notification_mark_read",
    ),
    path(
        "read-all/",
        NotificationMarkAllReadView.as_view(),
        name="notification_mark_all_read",
    ),
    path(
        "admin/announce/",
        AdminBroadcastNotificationView.as_view(),
        name="admin_broadcast_notification",
    ),
]
