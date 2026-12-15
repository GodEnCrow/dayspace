from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import (
    get_object_or_404,
    redirect,
    render,
)
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.http import HttpResponseBadRequest

from news.models import NewsArticle

from .models import AdaptationEvent
from .services import (
    get_category_weights,
    save_feedback,
    reset_adaptation,
)


@login_required
@require_POST
def feedback_view(request, article_id):

    article = get_object_or_404(
        NewsArticle,
        id=article_id,
        source__is_active=True,
    )

    reaction = request.POST.get("reaction")

    if reaction not in ("-1", "0", "1"):
        return HttpResponseBadRequest(
            "Недопустимая оценка."
        )

    save_feedback(
        request.user,
        article,
        int(reaction),
    )

    params = urlencode({
        "date": request.POST.get("date", ""),
        "category": request.POST.get("category", ""),
    })

    return redirect(
        reverse("dashboard") + "?" + params + "#news"
    )


@login_required
def adaptation_view(request):

    weights = get_category_weights(request.user)

    events = AdaptationEvent.objects.filter(
        user=request.user
    ).select_related(
        "article",
        "article__category",
    )[:30]

    return render(
        request,
        "recommendations/adaptation.html",
        {
            "weights": weights,
            "events": events,
        },
    )


@login_required
@require_POST
def reset_view(request):

    reset_adaptation(request.user)

    messages.success(
        request,
        "Адаптация сброшена. Ваши интересы сохранены."
    )

    return redirect("adaptation")