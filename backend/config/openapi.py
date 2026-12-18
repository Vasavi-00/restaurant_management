from django.http import HttpResponse
from django.urls import URLPattern, URLResolver, get_resolver
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


def _iter_api_routes(patterns, prefix=""):
    for entry in patterns:
        if isinstance(entry, URLResolver):
            yield from _iter_api_routes(entry.url_patterns, prefix + str(entry.pattern))
        elif isinstance(entry, URLPattern):
            full_path = "/" + (prefix + str(entry.pattern)).lstrip("/")
            if full_path.startswith("/api/"):
                yield full_path, entry


def _convert_django_path_to_openapi(path_str: str) -> str:
    import re

    return re.sub(r"<(?:[^:>]+:)?([^>]+)>", r"{\1}", path_str)


class OpenAPISchemaView(APIView):
    """Generates a live OpenAPI 3.0.3 JSON specification for all Zestora REST API routes."""

    permission_classes = [AllowAny]

    def get(self, request):
        resolver = get_resolver()
        paths = {}

        for raw_path, pattern in _iter_api_routes(resolver.url_patterns):
            if raw_path in ("/api/schema/", "/api/docs/"):
                continue
            oa_path = _convert_django_path_to_openapi(raw_path)
            tag = oa_path.strip("/").split("/")[1] if len(oa_path.strip("/").split("/")) > 1 else "api"
            view_cls = getattr(pattern.callback, "view_class", None)
            doc = (view_cls.__doc__ or pattern.name or oa_path).strip() if view_cls else (pattern.name or oa_path)

            methods = ["get"]
            if view_cls is not None and hasattr(view_cls, "http_method_names"):
                methods = [
                    m
                    for m in view_cls.http_method_names
                    if m not in ("options", "head", "trace") and hasattr(view_cls, m)
                ]

            path_item = {}
            for method in methods:
                path_item[method] = {
                    "tags": [tag],
                    "summary": doc,
                    "operationId": f"{pattern.name or oa_path}_{method}",
                    "responses": {
                        "200": {"description": "Successful response"},
                        "400": {"description": "Validation error"},
                        "401": {"description": "Authentication required"},
                        "403": {"description": "Permission denied"},
                    },
                }
            if path_item:
                paths[oa_path] = path_item

        spec = {
            "openapi": "3.0.3",
            "info": {
                "title": "Zestora Food Delivery & Restaurant Management API",
                "version": "1.0.0",
                "description": (
                    "Multi-portal REST API for Customers, Restaurant Partners, Delivery Partners, and Platform Admins."
                ),
            },
            "servers": [{"url": request.build_absolute_uri("/").rstrip("/")}],
            "components": {
                "securitySchemes": {
                    "bearerAuth": {
                        "type": "http",
                        "scheme": "bearer",
                        "bearerFormat": "JWT",
                    }
                }
            },
            "security": [{"bearerAuth": []}],
            "paths": dict(sorted(paths.items())),
        }
        return Response(spec)


class SwaggerDocsView(APIView):
    """Interactive Swagger UI documentation served at /api/docs/."""

    permission_classes = [AllowAny]

    def get(self, request):
        schema_url = request.build_absolute_uri("/api/schema/")
        html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Zestora API Documentation (Swagger UI)</title>
  <link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css" />
</head>
<body>
  <div id="swagger-ui"></div>
  <script src="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
  <script>
    window.onload = function () {{
      SwaggerUIBundle({{
        url: "{schema_url}",
        dom_id: "#swagger-ui",
        persistAuthorization: true
      }});
    }};
  </script>
</body>
</html>"""
        return HttpResponse(html, content_type="text/html")
