from django.conf import settings
from django.db import models


class DailyEntertainment(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="daily_entertainment",
    )

    date = models.DateField()

    tarot_card = models.CharField(
        max_length=100,
        blank=True,
        default="",
    )

    dice_result = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
    )

    class Meta:
        constraints = [  # noqa: RUF012
            models.UniqueConstraint(
                fields=["user", "date"],
                name="unique_daily_entertainment",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(dice_result__isnull=True)
                    | models.Q(
                        dice_result__gte=1,
                        dice_result__lte=6,
                    )
                ),
                name="valid_dice_result",
            ),
        ]

        ordering = ["-date"]  # noqa: RUF012

    def __str__(self):
        return f"{self.user} — {self.date}"