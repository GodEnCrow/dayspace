from django.conf import settings
from django.db import models

from news.models import NewsArticle


class NewsFeedback(models.Model):

    class Reaction(models.IntegerChoices):
        LIKE = 1, "Интересно"
        DISLIKE = -1, "Не интересно"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="news_feedback",
    )

    article = models.ForeignKey(
        NewsArticle,
        on_delete=models.CASCADE,
        related_name="feedback",
    )

    reaction = models.IntegerField(
        choices=Reaction.choices,
    )

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                fields=["user", "article"],
                name="unique_news_feedback",
            ),
            models.CheckConstraint(
                condition=models.Q(reaction__in=[-1, 1]),
                name="valid_news_reaction",
            ),
        ]

    def __str__(self):
        return f"{self.user} — {self.get_reaction_display()}"


class AdaptationEvent(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="adaptation_events",
    )

    article = models.ForeignKey(
        NewsArticle,
        on_delete=models.CASCADE,
    )

    old_reaction = models.IntegerField(default=0)
    new_reaction = models.IntegerField(default=0)

    old_weight = models.IntegerField()
    new_weight = models.IntegerField()

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]  # noqa: RUF012

    def __str__(self):
        return f"{self.user}: {self.old_weight} → {self.new_weight}"