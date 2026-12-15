from django.db import models


class Category(models.Model):
    name = models.CharField(
        max_length=100,
        unique=True,
    )
    slug = models.SlugField(unique=True)

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ["id"]  # noqa: RUF012

    def __str__(self):
        return self.name


class NewsSource(models.Model):
    name = models.CharField(max_length=150)
    rss_url = models.URLField(
        max_length=500,
        unique=True,
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="sources",
    )
    is_active = models.BooleanField(default=True)

    last_success = models.DateTimeField(
        null=True,
        blank=True,
    )
    last_error = models.TextField(blank=True)

    def __str__(self):
        return f"{self.name} — {self.category.name}"


class NewsArticle(models.Model):
    source = models.ForeignKey(
        NewsSource,
        on_delete=models.PROTECT,
        related_name="articles",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="articles",
    )
    title = models.CharField(max_length=500)
    url = models.URLField(
        max_length=1000,
        unique=True,
    )
    published_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    fetched_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ["-published_at", "-id"]  # noqa: RUF012

    def __str__(self):
        return self.title