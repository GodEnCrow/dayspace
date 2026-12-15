from django.core.management.base import BaseCommand

from news.models import NewsSource
from news.services import fetch_source


class Command(BaseCommand):
    help = "Загрузка новостей из RSS-источников"

    def handle(self, *args, **options):

        sources = NewsSource.objects.filter(
            is_active=True
        )

        total_created = 0
        errors = 0

        for source in sources:

            self.stdout.write(
                f"Загрузка: {source}"
            )

            result = fetch_source(source)

            if result is None:
                errors += 1

                self.stdout.write(
                    self.style.WARNING(
                        f"Ошибка: {source.last_error}"
                    )
                )

            else:
                total_created += result

                self.stdout.write(
                    self.style.SUCCESS(
                        f"Добавлено новостей: {result}"
                    )
                )

        self.stdout.write(
            f"Всего добавлено: {total_created}"
        )

        self.stdout.write(
            f"Недоступных источников: {errors}"
        )