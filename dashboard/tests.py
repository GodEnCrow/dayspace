from datetime import date

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Profile
from entertainment.models import DailyEntertainment
from habits.models import Habit, HabitCompletion
from news.models import Category, NewsArticle, NewsSource
from recommendations.models import AdaptationEvent, NewsFeedback


class DashboardIntegrationTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="integration_user",
            password="TestPassword123!",
        )

        self.profile = Profile.objects.create(
            user=self.user,
            birth_date=date(2000, 5, 15),
        )

        self.category = Category.objects.create(
            name="Технологии",
            slug="technology",
        )

        self.source = NewsSource.objects.create(
            name="Test source",
            rss_url="https://example.com/rss",
            category=self.category,
        )

        self.article = NewsArticle.objects.create(
            source=self.source,
            category=self.category,
            title="Test article",
            url="https://example.com/article",
        )

        self.profile.interests.add(self.category)

        self.client.force_login(self.user)

        # Клиент с включённой проверкой CSRF
        self.secure_client = Client(
            enforce_csrf_checks=True
        )

        self.secure_client.force_login(self.user)

        self.today = timezone.localdate()

    # 1. Главная страница объединяет все модули
    def test_dashboard_modules(self):

        response = self.client.get(
            reverse("dashboard")
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn("weeks", response.context)
        self.assertIn("habits", response.context)
        self.assertIn("articles", response.context)
        self.assertIn("entertainment", response.context)

        self.assertContains(response, "Календарь")
        self.assertContains(response, "Мои привычки")
        self.assertContains(response, "Новости для вас")
        self.assertContains(response, "Гороскоп")

    # 2. Просмотр страницы не создаёт результатов
    def test_dashboard_read_only(self):

        for _ in range(2):
            self.client.get(reverse("dashboard"))

        self.assertEqual(
            DailyEntertainment.objects.count(), 0
        )

        self.assertEqual(
            HabitCompletion.objects.count(), 0
        )

        self.assertEqual(
            NewsFeedback.objects.count(), 0
        )

        self.assertEqual(
            AdaptationEvent.objects.count(), 0
        )

    # 3. Обработка некорректной даты календаря
    def test_invalid_calendar_date(self):

        for value in [
            "invalid",
            "2026-02-30",
            "2101-01-01",
        ]:

            with self.subTest(value=value):

                response = self.client.get(
                    reverse("dashboard"),
                    {"date": value},
                )

                self.assertEqual(
                    response.status_code, 200
                )

                self.assertEqual(
                    response.context["selected_date"],
                    self.today,
                )

    # 4. Запрет POST-запросов без CSRF-токена
    def test_csrf_protection(self):

        self.secure_client.get(
            reverse("dashboard")
        )

        requests_data = [
            (
                reverse("habit-list"),
                {"name": "Test habit"},
            ),
            (
                reverse(
                    "news-feedback",
                    args=[self.article.id],
                ),
                {"reaction": "1"},
            ),
            (
                reverse("entertainment-action"),
                {
                    "date": self.today.isoformat(),
                    "action": "dice",
                },
            ),
            (
                reverse("adaptation-reset"),
                {},
            ),
            (
                reverse("news-refresh"),
                {},
            ),
        ]

        for url, data in requests_data:

            with self.subTest(url=url):

                response = self.secure_client.post(
                    url,
                    data,
                )

                self.assertEqual(
                    response.status_code, 403
                )

        self.assertEqual(Habit.objects.count(), 0)
        self.assertEqual(NewsFeedback.objects.count(), 0)
        self.assertEqual(
            DailyEntertainment.objects.count(), 0
        )

    # 5. Корректный CSRF-токен разрешает запрос
    def test_valid_csrf_token(self):

        self.secure_client.get(
            reverse("dashboard")
        )

        token = self.secure_client.cookies[
            "csrftoken"
        ].value

        response = self.secure_client.post(
            reverse("habit-list"),
            {"name": "Чтение"},
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertEqual(
            response.status_code, 201
        )

        self.assertTrue(
            Habit.objects.filter(
                user=self.user,
                name="Чтение",
            ).exists()
        )

    # 6. Создание профиля при его отсутствии
    def test_create_missing_profile(self):

        new_user = User.objects.create_user(
            username="without_profile",
            password="TestPassword123!",
        )

        self.client.force_login(new_user)

        response = self.client.post(
            reverse("profile"),
            {
                "first_name": "Демо",
                "birth_date": "2000-01-01",
                "interests": [self.category.id],
            },
        )

        self.assertRedirects(
            response,
            reverse("profile"),
        )

        profile = Profile.objects.get(
            user=new_user
        )

        self.assertEqual(
            profile.birth_date,
            date(2000, 1, 1),
        )

        self.assertTrue(
            profile.interests.filter(
                id=self.category.id
            ).exists()
        )