from django.contrib import admin

from .models import (
    Category,
    NewsSource,
    NewsArticle,
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")


@admin.register(NewsSource)
class NewsSourceAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category",
        "is_active",
        "last_success",
    )

    list_filter = (
        "category",
        "is_active",
    )

    readonly_fields = (
        "last_success",
        "last_error",
    )


@admin.register(NewsArticle)
class NewsArticleAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "category",
        "source",
        "published_at",
    )

    list_filter = (
        "category",
        "source",
    )

    search_fields = ("title", "url")

    readonly_fields = ("fetched_at",)