from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import HttpResponse, JsonResponse
from django.urls import include, path, re_path
from django.views.static import serve as static_serve

from config.openapi import OpenAPISchemaView, SwaggerDocsView


def healthcheck_view(request):
    return JsonResponse({"status": "ok", "service": "zestora-platform"})


def spa_index_view(request):
    index_file = settings.FRONTEND_DIST_DIR / "index.html"
    if index_file.exists():
        return HttpResponse(index_file.read_text(encoding="utf-8"), content_type="text/html; charset=utf-8")
    return JsonResponse(
        {"service": "Zestora API", "docs": "/api/docs/", "health": "/api/health/"}
    )


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", healthcheck_view, name="healthcheck"),
    path("api/schema/", OpenAPISchemaView.as_view(), name="api_schema"),
    path("api/docs/", SwaggerDocsView.as_view(), name="api_docs"),
    path("api/accounts/", include("accounts.urls")),
    path("api/restaurants/", include("restaurants.urls")),
    path("api/addresses/", include("addresses.urls")),
    path("api/menu/", include("menu.urls")),
    path("api/products/", include("products.urls")),
    path("api/coupons/", include("coupons.urls")),
    path("api/cart/", include("cart.urls")),
    path("api/orders/", include("orders.urls")),
    path("api/payments/", include("payments.urls")),
    path("api/reviews/", include("reviews.urls")),
    path("api/notifications/", include("notifications.urls")),
    path("api/delivery/", include("delivery.urls")),
    path("api/reports/", include("reports.urls")),
    path("api/platform/", include("platform_ops.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
elif getattr(settings, "SERVE_MEDIA", False):
    urlpatterns += [
        re_path(
            r"^media/(?P<path>.*)$",
            static_serve,
            {"document_root": settings.MEDIA_ROOT},
        ),
    ]

if settings.FRONTEND_DIST_DIR.exists():
    urlpatterns += [
        re_path(r"^(?!api/|admin/|media/|static/|assets/).*$", spa_index_view, name="spa_fallback"),
    ]
