from django.contrib import admin

from .models import Habit, HabitCompletion


@admin.register(Habit)
class HabitAdmin(admin.ModelAdmin):
    list_display = (
        "name", "user", "created_at", "is_active"
    )
    list_filter = ("is_active",)
    search_fields = ("name", "user__username")


@admin.register(HabitCompletion)
class HabitCompletionAdmin(admin.ModelAdmin):
    list_display = ("habit", "date")
    list_filter = ("date",)
    search_fields = (
        "habit__name",
        "habit__user__username",
    )