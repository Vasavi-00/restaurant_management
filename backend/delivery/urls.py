from django.urls import path

from .views import (
    AdminAutoDispatchOrderView,
    AdminDeliveryApplicationsView,
    AdminDeliveryAssignmentListView,
    AdminReviewDeliveryApplicationView,
    AdminSettleDeliveryEarningView,
    DeliveryAssignmentListView,
    DeliveryAssignmentRespondView,
    DeliveryAssignmentStageView,
    DeliveryAvailabilityView,
    DeliveryDashboardView,
    DeliveryEarningsView,
    DeliveryFullProfileView,
    DeliveryLocationUpdateView,
    DeliverySupportTicketListCreateView,
)


urlpatterns = [
    path("dashboard/", DeliveryDashboardView.as_view(), name="delivery_dashboard"),
    path("profile/", DeliveryFullProfileView.as_view(), name="delivery_full_profile"),
    path("availability/", DeliveryAvailabilityView.as_view(), name="delivery_availability"),
    path("assignments/", DeliveryAssignmentListView.as_view(), name="delivery_assignments"),
    path(
        "assignments/<int:pk>/respond/",
        DeliveryAssignmentRespondView.as_view(),
        name="delivery_assignment_respond",
    ),
    path(
        "assignments/<int:pk>/stage/",
        DeliveryAssignmentStageView.as_view(),
        name="delivery_assignment_stage",
    ),
    path(
        "assignments/<int:pk>/location/",
        DeliveryLocationUpdateView.as_view(),
        name="delivery_assignment_location",
    ),
    path("earnings/", DeliveryEarningsView.as_view(), name="delivery_earnings"),
    path(
        "support/",
        DeliverySupportTicketListCreateView.as_view(),
        name="delivery_support",
    ),
    path(
        "admin/applications/",
        AdminDeliveryApplicationsView.as_view(),
        name="admin_delivery_applications",
    ),
    path(
        "admin/assignments/",
        AdminDeliveryAssignmentListView.as_view(),
        name="admin_delivery_assignments",
    ),
    path(
        "admin/applications/<int:user_id>/review/",
        AdminReviewDeliveryApplicationView.as_view(),
        name="admin_review_delivery_application",
    ),
    path(
        "admin/settlements/<int:pk>/settle/",
        AdminSettleDeliveryEarningView.as_view(),
        name="admin_settle_delivery_earning",
    ),
    path(
        "admin/auto-dispatch/<str:order_number>/",
        AdminAutoDispatchOrderView.as_view(),
        name="admin_auto_dispatch_order",
    ),
]
