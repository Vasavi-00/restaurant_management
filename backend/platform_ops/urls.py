from django.urls import path

from .views import (
    AdminAuditLogListView,
    AdminCommissionOverviewView,
    AdminCustomerDetailView,
    AdminPlatformSettingHistoryView,
    AdminPlatformSettingsView,
    AdminRestaurantCommissionUpdateView,
    AdminRestaurantDetailInsightsView,
    AdminRestaurantSettlementCreateView,
    AdminRestaurantSettlementMarkSettledView,
    AdminSupportTicketListView,
    AdminSupportTicketUpdateView,
    PublicPlatformSettingsView,
    SupportTicketListCreateView,
)

urlpatterns = [
    path("settings/public/", PublicPlatformSettingsView.as_view(), name="public_platform_settings"),
    path("settings/", AdminPlatformSettingsView.as_view(), name="admin_platform_settings"),
    path(
        "settings/history/",
        AdminPlatformSettingHistoryView.as_view(),
        name="admin_platform_setting_history",
    ),
    path("audit-logs/", AdminAuditLogListView.as_view(), name="admin_audit_logs"),
    path("support/tickets/", SupportTicketListCreateView.as_view(), name="support_tickets"),
    path(
        "support/admin/tickets/",
        AdminSupportTicketListView.as_view(),
        name="admin_support_tickets",
    ),
    path(
        "support/admin/tickets/<int:pk>/",
        AdminSupportTicketUpdateView.as_view(),
        name="admin_support_ticket_update",
    ),
    path("commissions/", AdminCommissionOverviewView.as_view(), name="admin_commissions"),
    path(
        "commissions/restaurants/<int:pk>/",
        AdminRestaurantCommissionUpdateView.as_view(),
        name="admin_restaurant_commission_update",
    ),
    path(
        "settlements/restaurants/<int:pk>/",
        AdminRestaurantSettlementCreateView.as_view(),
        name="admin_restaurant_settlement_create",
    ),
    path(
        "settlements/<int:pk>/settle/",
        AdminRestaurantSettlementMarkSettledView.as_view(),
        name="admin_restaurant_settlement_settle",
    ),
    path(
        "customers/<int:pk>/",
        AdminCustomerDetailView.as_view(),
        name="admin_customer_detail",
    ),
    path(
        "restaurants/<int:pk>/insights/",
        AdminRestaurantDetailInsightsView.as_view(),
        name="admin_restaurant_insights",
    ),
]
