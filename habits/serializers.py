from django.utils import timezone
from rest_framework import serializers

from .models import Habit


class HabitSerializer(serializers.ModelSerializer):

    class Meta:
        model = Habit
        fields = ("id", "name", "created_at")
        read_only_fields = ("id", "created_at")


class CompletionSerializer(serializers.Serializer):
    date = serializers.DateField()
    completed = serializers.BooleanField()

    def validate_date(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError(
                "Нельзя отметить выполнение "
                "привычки в будущем."
            )

        return value