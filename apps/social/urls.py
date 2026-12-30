from django.urls import path

from apps.social import views

app_name = "social"

urlpatterns = [
    path("", views.feed, name="feed"),
]