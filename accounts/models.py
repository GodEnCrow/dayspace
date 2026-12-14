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

    def __str__(self):
        return self.user.username