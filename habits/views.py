from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Habit, HabitCompletion
from .serializers import (
    CompletionSerializer,
    HabitSerializer,
)


class HabitViewSet(viewsets.ModelViewSet):
    serializer_class = HabitSerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return Habit.objects.filter(
            user=self.request.user,
            is_active=True,
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=["is_active"])

    @action(detail=True, methods=["post"])
    def completion(self, request, pk=None):
        habit = self.get_object()

        serializer = CompletionSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        selected_date = serializer.validated_data["date"]
        completed = serializer.validated_data["completed"]

        if completed:
            HabitCompletion.objects.get_or_create(
                habit=habit,
                date=selected_date,
            )
        else:
            HabitCompletion.objects.filter(
                habit=habit,
                date=selected_date,
            ).delete()

        return Response({
            "habit_id": habit.id,
            "date": selected_date.isoformat(),
            "completed": completed,
        })