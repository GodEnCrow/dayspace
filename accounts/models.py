from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


def validate_birth_date(value):
    if value > timezone.localdate():
        raise ValidationError(
            "Дата рождения не может быть в будущем."
        )


class Profile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )

    birth_date = models.DateField(
        verbose_name="Дата рождения",
        validators=[validate_birth_date],
    )

    # Новое поле: интересы пользователя
    interests = models.ManyToManyField(
        "news.Category",
        blank=True,
        related_name="interested_profiles",
        verbose_name="Интересы",
    )

    @property
    def age(self):
        today = timezone.localdate()

        age = today.year - self.birth_date.year

        if (today.month, today.day) < (
            self.birth_date.month,
            self.birth_date.day,
        ):
            age -= 1

        return age

    @property
    def zodiac_sign(self):
        signs = [
            (1, 20, "Козерог", "Водолей"),
            (2, 19, "Водолей", "Рыбы"),
            (3, 21, "Рыбы", "Овен"),
            (4, 20, "Овен", "Телец"),
            (5, 21, "Телец", "Близнецы"),
            (6, 21, "Близнецы", "Рак"),
            (7, 23, "Рак", "Лев"),
            (8, 23, "Лев", "Дева"),
            (9, 23, "Дева", "Весы"),
            (10, 23, "Весы", "Скорпион"),
            (11, 22, "Скорпион", "Стрелец"),
            (12, 22, "Стрелец", "Козерог"),
        ]

        for month, boundary, first, second in signs:
            if self.birth_date.month == month:
                if self.birth_date.day < boundary:
                    return first

                return second

    def __str__(self):
        return self.user.username