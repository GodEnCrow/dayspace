from django.core.management.base import BaseCommand

from news.models import Category, NewsSource


SOURCES = [
    (
        "technology",
        "Технологии",
        "Ведомости",
        "https://www.vedomosti.ru/rss/rubric/technology",
    ),
    (
        "ai",
        "Искусственный интеллект",
        "Хабр",
        "https://habr.com/ru/rss/hubs/artificial_intelligence/articles/",
    ),
    (
        "science",
        "Наука",
        "МК",
        "https://www.mk.ru/rss/science/index.xml",
    ),
    (
        "business",
        "Бизнес",
        "Ведомости",
        "https://www.vedomosti.ru/rss/rubric/business",
    ),
    (
        "sport",
        "Спорт",
        "МК",
        "https://www.mk.ru/rss/sport/index.xml",
    ),
    (
        "culture",
        "Культура",
        "МК",
        "https://www.mk.ru/rss/culture/index.xml",
    ),
    (
        "health",
        "Здоровье",
        "АиФ",
        "https://aif.ru/rss/health.php",
    ),
]


class Command(BaseCommand):
    help = "Создание категорий и RSS-источников"

    def handle(self, *args, **options):
        for slug, name, source_name, url in SOURCES:

            category, _ = Category.objects.update_or_create(
                slug=slug,
                defaults={"name": name},
            )

            NewsSource.objects.update_or_create(
                rss_url=url,
                defaults={
                    "name": source_name,
                    "category": category,
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Категории и источники созданы."
            )
        )