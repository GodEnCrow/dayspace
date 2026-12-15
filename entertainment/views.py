from datetime import date
from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.http import HttpResponseBadRequest
from django.shortcuts import redirect
from django.urls import reverse
from django.views.decorators.http import require_POST

from .services import draw_tarot, roll_dice


@login_required
@require_POST
def entertainment_action(request):

    try:
        selected_date = date.fromisoformat(
            request.POST.get("date", "")
        )

        if not 1900 <= selected_date.year <= 2100:
            raise ValueError

    except ValueError:
        return HttpResponseBadRequest(
            "Некорректная дата."
        )

    action = request.POST.get("action")

    if action == "tarot":

        draw_tarot(
            request.user,
            selected_date,
        )

    elif action == "dice":

        roll_dice(
            request.user,
            selected_date,
        )

    else:
        return HttpResponseBadRequest(
            "Неизвестное действие."
        )

    params = urlencode({
        "date": selected_date.isoformat(),
        "category": request.POST.get("category", ""),
    })

    return redirect(
        reverse("dashboard")
        + "?"
        + params
        + "#entertainment"
    )