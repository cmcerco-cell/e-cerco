from django.contrib import admin
from django.http import JsonResponse
from django.urls import path , include
from django.views.generic import TemplateView



def health(request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("",include("apps.core.urls")),
    path("health/", health, name="health"),
    path("accounts/", include("apps.accounts.urls")),
    path("accounts/", include("django.contrib.auth.urls")),
    path("social/", include("apps.social.urls")),
]
