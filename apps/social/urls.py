from django.urls import path

from apps.social import views

app_name = "social"

urlpatterns = [
    path("", views.feed, name="feed"),
    path(
        "publications/<int:publication_id>/like/",
        views.like_publication,
        name="like_publication",
    ),
    path(
        "publications/<int:publication_id>/unlike/",
        views.unlike_publication,
        name="unlike_publication",
    ),
]