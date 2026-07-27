from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)


def healthz(request):
    """Plain, unauthenticated liveness check for Docker/nginx (not a DRF
    view, so the global IsAuthenticated default permission doesn't apply)."""
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path('healthz/', healthz, name='healthz'),
    path('admin/', admin.site.urls),
    path('auth/', include('Auth.urls')),
    path('api/', include('Auth.api_urls')),
    path('api/', include('appointments.urls')),
    path('api/', include('notifications.urls')),
    path('api/', include('reviews.urls')),

    # drf spectucal endpoints
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),

    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),

    path(
        "api/redoc/",
        SpectacularRedocView.as_view(url_name="schema"),
        name="redoc",
    ),
]
