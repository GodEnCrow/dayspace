from django.contrib.auth import login
from django.db import transaction
from django.shortcuts import redirect, render

from .forms import RegistrationForm
from .models import Profile

from django.contrib import messages
from django.contrib.auth.decorators import login_required

from .forms import ProfileForm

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

@login_required
def profile_view(request):
    profile = Profile.objects.filter(
        user=request.user
    ).first()

    if request.method == "POST":
        form = ProfileForm(
            request.POST,
            instance=profile,
            user=request.user,
        )

        if form.is_valid():
            with transaction.atomic():
                request.user.first_name = (
                    form.cleaned_data["first_name"]
                )

                request.user.save(
                    update_fields=["first_name"]
                )

                profile = form.save(commit=False)
                profile.user = request.user
                profile.save()
                form.save_m2m()

            messages.success(
                request,
                "Настройки профиля сохранены."
            )

            return redirect("profile")

    else:
        form = ProfileForm(
            instance=profile,
            user=request.user,
        )

    return render(
        request,
        "accounts/profile.html",
        {
            "form": form,
            "profile": profile,
        },
    )