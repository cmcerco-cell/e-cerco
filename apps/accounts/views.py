from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode

from .forms import UserRegistrationForm
from .tokens import email_verification_token

User = get_user_model()


def register(request):
    if request.method == "POST":
        form = UserRegistrationForm(request.POST)

        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False
            user.save()

            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = email_verification_token.make_token(user)

            verification_path = reverse(
                "verify-email",
                kwargs={"uidb64": uid, "token": token},
            )

            verification_url = request.build_absolute_uri(
                verification_path
            )

            send_mail(
                subject="Vérification de votre adresse email - e-cerco",
                message=f"Confirmez votre adresse email en cliquant sur ce lien : {verification_url}",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
            )

            return redirect("login")

    else:
        form = UserRegistrationForm()

    return render(request, "register.html", {"form": form})




def verify_email(request, uidb64, token):
    try:
        uid = urlsafe_base64_decode(uidb64).decode()
        user = User.objects.get(pk=uid)

    except (
        TypeError,
        ValueError,
        OverflowError,
        UnicodeDecodeError,
        User.DoesNotExist,
    ):
        return HttpResponse(
            "Lien de vérification invalide.",
            status=400,
        )

    if email_verification_token.check_token(user, token):
        user.is_active = True
        user.save(update_fields=["is_active"])

        return HttpResponse("Adresse email vérifiée avec succès.")

    return HttpResponse("Lien invalide ou expiré.", status=400)

