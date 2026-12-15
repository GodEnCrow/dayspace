from django.contrib import admin

from .models import DailyEntertainment


@admin.register(DailyEntertainment)
class DailyEntertainmentAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "date",
        "tarot_card",
        "dice_result",
    )

    list_filter = ("date",)

    search_fields = (
        "user__username",
        "tarot_card",
    )