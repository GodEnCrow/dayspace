from django.db.models import (
    Case,
    When,
    Value,
    IntegerField,
    F,
)

from news.models import NewsArticle


def get_recommended_news(user, limit=12):
    profile = getattr(user, "profile", None)

    interest_ids = (
        list(
            profile.interests.values_list(
                "id",
                flat=True,
            )
        )
        if profile else []
    )

    articles = NewsArticle.objects.filter(
        source__is_active=True
    ).select_related(
        "category",
        "source",
    ).annotate(
        score=Case(
            When(
                category_id__in=interest_ids,
                then=Value(5),
            ),
            default=Value(0),
            output_field=IntegerField(),
        )
    ).order_by(
        "-score",
        F("published_at").desc(nulls_last=True),
        "-fetched_at",
        "-id",
    )

    return articles[:limit]