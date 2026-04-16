from django.urls import path, include
from django.contrib import admin
from django.http import JsonResponse


def health_check(request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", health_check),  # Public health check for Railway
    path("api/auth/", include("accounts.urls")),
    path("api/alumni-connect/", include("alumni_connect.urls")),
    path("api/queries/", include("queries.urls")),
    path("api/notifications/", include("notifications.urls")),
    path("api/events/", include("events.urls")),
]
