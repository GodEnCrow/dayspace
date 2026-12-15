from django.db import transaction
from django.db.models import (
    Case,
    When,
    Value,
    IntegerField,
    F,
    Sum,
)

from news.models import Category, NewsArticle

from .models import NewsFeedback, AdaptationEvent


BASE_WEIGHT = 5
REACTION_WEIGHT = 2
MIN_WEIGHT = -10
MAX_WEIGHT = 10


def limit_weight(weight):
    return max(MIN_WEIGHT, min(MAX_WEIGHT, weight))


def get_interest_ids(user):
    profile = getattr(user, "profile", None)

    if profile is None:
        return set()

    return set(
        profile.interests.values_list("id", flat=True)
    )


def get_adaptive_weight(user, category_id):
    result = NewsFeedback.objects.filter(
        user=user,
        article__category_id=category_id,
    ).aggregate(
        total=Sum("reaction")
    )

    total = result["total"] or 0

    return limit_weight(total * REACTION_WEIGHT)


def get_category_weights(user):
    interest_ids = get_interest_ids(user)

    reactions = NewsFeedback.objects.filter(
        user=user,
    ).values(
        "article__category_id"
    ).annotate(
        total=Sum("reaction")
    )

    reaction_totals = {
        item["article__category_id"]: item["total"]
        for item in reactions
    }

    weights = []

    for category in Category.objects.all():

        base = (
            BASE_WEIGHT
            if category.id in interest_ids
            else 0
        )

        adaptive = limit_weight(
            reaction_totals.get(category.id, 0)
            * REACTION_WEIGHT
        )

        weights.append({
            "category": category,
            "base": base,
            "adaptive": adaptive,
            "total": base + adaptive,
        })

    return weights


@transaction.atomic
def save_feedback(user, article, reaction):

    if reaction not in (-1, 0, 1):
        raise ValueError("Недопустимая оценка.")

    feedback = NewsFeedback.objects.filter(
        user=user,
        article=article,
    ).first()

    old_reaction = feedback.reaction if feedback else 0

    if old_reaction == reaction:
        return

    old_weight = get_adaptive_weight(
        user,
        article.category_id,
    )

    if reaction == 0:

        if feedback:
            feedback.delete()

    else:

        NewsFeedback.objects.update_or_create(
            user=user,
            article=article,
            defaults={"reaction": reaction},
        )

    new_weight = get_adaptive_weight(
        user,
        article.category_id,
    )

    AdaptationEvent.objects.create(
        user=user,
        article=article,
        old_reaction=old_reaction,
        new_reaction=reaction,
        old_weight=old_weight,
        new_weight=new_weight,
    )


@transaction.atomic
def reset_adaptation(user):

    NewsFeedback.objects.filter(
        user=user
    ).delete()

    AdaptationEvent.objects.filter(
        user=user
    ).delete()


def get_recommended_news(
    user,
    limit=12,
    category_slug="",
):

    weights = get_category_weights(user)

    weights_by_id = {
        item["category"].id: item
        for item in weights
    }

    articles = NewsArticle.objects.filter(
        source__is_active=True
    ).select_related(
        "category",
        "source",
    )

    if category_slug:
        articles = articles.filter(
            category__slug=category_slug
        )

    articles = articles.annotate(
        score=Case(
            *[
                When(
                    category_id=item["category"].id,
                    then=Value(item["total"]),
                )
                for item in weights
            ],
            default=Value(0),
            output_field=IntegerField(),
        )
    ).order_by(
        "-score",
        F("published_at").desc(nulls_last=True),
        "-fetched_at",
        "-id",
    )

    articles = list(articles[:limit])

    feedback = dict(
        NewsFeedback.objects.filter(
            user=user,
            article_id__in=[
                article.id for article in articles
            ],
        ).values_list(
            "article_id",
            "reaction",
        )
    )

    for article in articles:

        weight = weights_by_id[article.category_id]

        article.base_score = weight["base"]
        article.adaptive_score = weight["adaptive"]
        article.reaction = feedback.get(article.id, 0)

    return articles