from django.contrib import admin

from .models import NewsFeedback, AdaptationEvent


@admin.register(NewsFeedback)
class NewsFeedbackAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "article",
        "reaction",
        "updated_at",
    )

    list_filter = ("reaction",)


@admin.register(AdaptationEvent)
class AdaptationEventAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "article",
        "old_weight",
        "new_weight",
        "created_at",
    )

    readonly_fields = (
        "user",
        "article",
        "old_reaction",
        "new_reaction",
        "old_weight",
        "new_weight",
        "created_at",
    )