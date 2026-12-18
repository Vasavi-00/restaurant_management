from django.contrib.auth import get_user_model
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminRole
from .models import Notification
from .serializers import NotificationSerializer

User = get_user_model()


class NotificationListView(generics.ListAPIView):
    """List the authenticated user's notifications."""

    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)


class NotificationMarkReadView(APIView):
    """Mark a single notification as read."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        notif = Notification.objects.filter(pk=pk, user=request.user).first()
        if notif is None:
            return Response(
                {"detail": "Notification not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        notif.is_read = True
        notif.save(update_fields=["is_read"])
        return Response(NotificationSerializer(notif).data)


class NotificationMarkAllReadView(APIView):
    """Mark all unread notifications as read for the authenticated user."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        updated = Notification.objects.filter(user=request.user, is_read=False).update(
            is_read=True
        )
        return Response({"marked_read": updated})


class AdminBroadcastNotificationView(APIView):
    """Allow Platform Admin to send announcements to All Users or a specific role and inspect recent announcements."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        recent = Notification.objects.select_related("user").order_by("-created_at")[:40]
        return Response(
            [
                {
                    "id": n.id,
                    "username": n.user.username,
                    "role": n.user.role,
                    "event_type": n.event_type,
                    "title": n.title,
                    "message": n.message,
                    "is_read": n.is_read,
                    "created_at": n.created_at,
                }
                for n in recent
            ]
        )

    def post(self, request):
        target_role = str(request.data.get("target_role") or "ALL").strip().upper()
        title = str(request.data.get("title") or "").strip()
        message = str(request.data.get("message") or "").strip()

        if not title or not message:
            return Response(
                {"detail": "Both title and message are required for announcements."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        users_qs = User.objects.filter(is_active=True)
        if target_role in {
            User.Role.CUSTOMER,
            User.Role.RESTAURANT,
            User.Role.DELIVERY,
            User.Role.ADMIN,
        }:
            users_qs = users_qs.filter(role=target_role)
        elif target_role != "ALL":
            return Response(
                {"detail": "Invalid target_role. Choose ALL, CUSTOMER, RESTAURANT, DELIVERY, or ADMIN."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        recipients = list(users_qs)
        Notification.objects.bulk_create(
            [
                Notification(
                    user=u,
                    event_type=Notification.EventType.ANNOUNCEMENT,
                    title=title,
                    message=message,
                )
                for u in recipients
            ]
        )

        from platform_ops.services import log_admin_action

        log_admin_action(
            request.user,
            "ANNOUNCEMENT_BROADCAST",
            "Notification",
            target_role,
            f"Broadcast '{title}' to {len(recipients)} {target_role} user(s).",
            metadata={"recipients_count": len(recipients), "target_role": target_role},
            request=request,
        )

        return Response(
            {"recipients_count": len(recipients), "target_role": target_role, "title": title},
            status=status.HTTP_201_CREATED,
        )
