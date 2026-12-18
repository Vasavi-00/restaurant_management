from django.urls import path

from .views import (
    AdminReportExportCSVView,
    AdminReportsOverviewView,
    PartnerReportsOverviewView,
)


urlpatterns = [
    path(
        "admin/overview/",
        AdminReportsOverviewView.as_view(),
        name="admin_reports_overview",
    ),
    path(
        "admin/export/",
        AdminReportExportCSVView.as_view(),
        name="admin_reports_export_csv",
    ),
    path(
        "partner/overview/",
        PartnerReportsOverviewView.as_view(),
        name="partner_reports_overview",
    ),
]
