import logging
from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.shortcuts import redirect
from django.urls import reverse
from django.views.decorators.http import require_POST

from .services import refresh_news_sources


logger = logging.getLogger(__name__)

REFRESH_LOCK_KEY = "news_refresh_lock"
REFRESH_COOLDOWN_KEY = "news_refresh_cooldown"

LOCK_TIMEOUT = 300
COOLDOWN_TIMEOUT = 60


@login_required
@require_POST
def refresh_news_view(request):

    notice = {
        "level": "warning",
        "text": "",
    }

    acquired = cache.add(
        REFRESH_LOCK_KEY,
        True,
        timeout=LOCK_TIMEOUT,
    )

    if not acquired:

        notice["text"] = (
            "Новости уже обновляются. "
            "Попробуйте немного позже."
        )

    else:

        try:

            if cache.get(REFRESH_COOLDOWN_KEY):

                notice["text"] = (
                    "Новости недавно обновлялись. "
                    "Повторите попытку через минуту."
                )

            else:

                try:
                    result = refresh_news_sources()

                    total = result["sources"]
                    created = result["created"]
                    failed = result["failed"]

                    if total == 0:

                        notice["text"] = (
                            "Нет активных источников новостей."
                        )

                    elif failed == total:

                        notice["text"] = (
                            "Не удалось обновить новости. "
                            "Ранее загруженные публикации "
                            "остаются доступны."
                        )

                    elif failed > 0:

                        notice["text"] = (
                            f"Добавлено публикаций: {created}. "
                            f"Недоступных источников: {failed}."
                        )

                    else:

                        notice["level"] = "success"

                        notice["text"] = (
                            f"Новости успешно обновлены. "
                            f"Добавлено публикаций: {created}."
                        )

                except Exception:

                    logger.exception(
                        "Unexpected news refresh error"
                    )

                    notice["level"] = "error"

                    notice["text"] = (
                        "Произошла ошибка при обновлении "
                        "новостей. Попробуйте позже."
                    )

                finally:

                    cache.set(
                        REFRESH_COOLDOWN_KEY,
                        True,
                        timeout=COOLDOWN_TIMEOUT,
                    )

        finally:
            cache.delete(REFRESH_LOCK_KEY)

    request.session["news_refresh_notice"] = notice

    params = urlencode({
        "date": request.POST.get("date", ""),
        "category": request.POST.get("category", ""),
    })

    return redirect(
        reverse("dashboard")
        + "?"
        + params
        + "#news"
    )