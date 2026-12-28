from django.urls import path
from .views import register, verify_email
from .views import register, verify_email, edit_profile

urlpatterns = [
    path("", register, name="register"),
    path("verify/<uidb64>/<token>/", verify_email, name="verify-email"),
    path("profile/edit/", edit_profile, name="edit-profile"),
]