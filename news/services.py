from datetime import datetime, timezone as dt_timezone
from urllib.parse import urlparse

import feedparser
import requests

from django.utils import timezone
from django.utils.html import strip_tags

from .models import NewsArticle, NewsSource


def fetch_source(source, limit=30):
    try:
        response = requests.get(
            source.rss_url,
            timeout=(5, 10),
            headers={
                "User-Agent": "DaySpace RSS Reader/1.0"
            },
        )

        response.raise_for_status()

        feed = feedparser.parse(response.content)

        if not feed.entries:
            raise ValueError(
                "Источник вернул пустую "
                "или некорректную RSS-ленту."
            )

        created_count = 0
        valid_count = 0

        for entry in feed.entries[:limit]:

            title = strip_tags(
                entry.get("title", "")
            ).strip()

            url = entry.get("link", "").strip()

            parsed_url = urlparse(url)

            if not title or not parsed_url.hostname:
                continue

            if parsed_url.scheme not in ("http", "https"):
                continue

            if len(url) > 1000:
                continue

            published = entry.get(
                "published_parsed"
            ) or entry.get("updated_parsed")

            published_at = (
                datetime(
                    *published[:6],
                    tzinfo=dt_timezone.utc,
                )
                if published else None
            )

            valid_count += 1

            article, created = NewsArticle.objects.get_or_create(
                url=url,
                defaults={
                    "source": source,
                    "category": source.category,
                    "title": title[:500],
                    "published_at": published_at,
                },
            )

            if created:
                created_count += 1

        if not valid_count:
            raise ValueError(
                "В RSS-ленте нет корректных публикаций."
            )

        source.last_success = timezone.now()
        source.last_error = ""

        source.save(
            update_fields=[
                "last_success",
                "last_error",
            ]
        )

        return created_count

    except (requests.RequestException, ValueError) as error:
        source.last_error = str(error)[:1000]

        source.save(
            update_fields=["last_error"]
        )

        return None

def refresh_news_sources():
    sources = list(
        NewsSource.objects.filter(
            is_active=True
        ).select_related("category")
    )

    created_count = 0
    failed_count = 0

    for source in sources:
        result = fetch_source(source)

        if result is None:
            failed_count += 1
        else:
            created_count += result

    return {
        "sources": len(sources),
        "created": created_count,
        "failed": failed_count,
    }