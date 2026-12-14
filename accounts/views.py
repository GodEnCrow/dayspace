from django.contrib.auth import login
from django.db import transaction
from django.shortcuts import redirect, render

from .forms import RegistrationForm
from .models import Profile


def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = RegistrationForm(request.POST)

        if form.is_valid():
            with transaction.atomic():
                user = form.save()

                Profile.objects.create(
                    user=user,
                    birth_date=form.cleaned_data["birth_date"],
                )

            login(request, user)

            return redirect("dashboard")

    else:
        form = RegistrationForm()

    return render(
        request,
        "accounts/register.html",
        {"form": form},
    )