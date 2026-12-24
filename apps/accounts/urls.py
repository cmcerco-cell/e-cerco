from django.urls import path
from .views import register, verify_email

urlpatterns = [
    path("", register, name="register"),
    path("verify/<uidb64>/<token>/", verify_email, name="verify-email"),
]