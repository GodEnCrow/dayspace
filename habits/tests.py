from datetime import timedelta

from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Habit, HabitCompletion


class HabitTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser",
            password="TestPassword123!",
        )

        self.other_user = User.objects.create_user(
            username="otheruser",
            password="TestPassword123!",
        )

        self.client.force_login(self.user)

        self.habit = Habit.objects.create(
            user=self.user,
            name="Чтение",
        )

        self.other_habit = Habit.objects.create(
            user=self.other_user,
            name="Спорт",
        )

        self.today = timezone.localdate()

    # 1. Создание привычки
    def test_create_habit(self):
        response = self.client.post(
            reverse("habit-list"),
            {"name": "Зарядка"},
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        self.assertTrue(
            Habit.objects.filter(
                user=self.user,
                name="Зарядка",
            ).exists()
        )

    # 2. Получение только своих привычек
    def test_habit_list(self):
        response = self.client.get(
            reverse("habit-list")
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["name"], "Чтение")

    # 3. Редактирование привычки
    def test_update_habit(self):
        response = self.client.patch(
            reverse("habit-detail", args=[self.habit.id]),
            {"name": "Чтение 30 минут"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.habit.refresh_from_db()

        self.assertEqual(
            self.habit.name,
            "Чтение 30 минут",
        )

    # 4. Отметки за разные дни без дублирования
    def test_completion(self):
        url = reverse(
            "habit-completion",
            args=[self.habit.id],
        )

        yesterday = self.today - timedelta(days=1)

        for day in [yesterday, self.today, self.today]:
            response = self.client.post(
                url,
                {
                    "date": day.isoformat(),
                    "completed": True,
                },
                format="json",
            )

            self.assertEqual(response.status_code, 200)

        self.assertEqual(
            HabitCompletion.objects.filter(
                habit=self.habit
            ).count(),
            2,
        )

        response = self.client.post(
            url,
            {
                "date": self.today.isoformat(),
                "completed": False,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            HabitCompletion.objects.filter(
                habit=self.habit,
                date=self.today,
            ).exists()
        )

        self.assertTrue(
            HabitCompletion.objects.filter(
                habit=self.habit,
                date=yesterday,
            ).exists()
        )

    # 5. Запрет выполнения в будущем
    def test_future_completion(self):
        tomorrow = self.today + timedelta(days=1)

        response = self.client.post(
            reverse(
                "habit-completion",
                args=[self.habit.id],
            ),
            {
                "date": tomorrow.isoformat(),
                "completed": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(HabitCompletion.objects.count(), 0)

    # 6. Архивирование с сохранением истории
    def test_archive_habit(self):
        HabitCompletion.objects.create(
            habit=self.habit,
            date=self.today,
        )

        response = self.client.delete(
            reverse("habit-detail", args=[self.habit.id])
        )

        self.assertEqual(response.status_code, 204)

        self.habit.refresh_from_db()

        self.assertFalse(self.habit.is_active)

        self.assertTrue(
            HabitCompletion.objects.filter(
                habit=self.habit
            ).exists()
        )

        response = self.client.get(
            reverse("habit-list")
        )

        self.assertEqual(len(response.data), 0)

    # 7. Запрет доступа к чужим привычкам
    def test_foreign_habit_access(self):
        url = reverse(
            "habit-detail",
            args=[self.other_habit.id],
        )

        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

        response = self.client.patch(
            url,
            {"name": "Новое название"},
            format="json",
        )
        self.assertEqual(response.status_code, 404)

        response = self.client.delete(url)
        self.assertEqual(response.status_code, 404)

        response = self.client.post(
            reverse(
                "habit-completion",
                args=[self.other_habit.id],
            ),
            {
                "date": self.today.isoformat(),
                "completed": True,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 404)

    # 8. Запрет доступа без авторизации
    def test_unauthenticated_access(self):
        self.client.logout()

        response = self.client.get(
            reverse("habit-list")
        )

        self.assertEqual(response.status_code, 403)

    # 9. Проверка пустого названия
    def test_empty_name(self):
        response = self.client.post(
            reverse("habit-list"),
            {"name": "   "},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    # 10. Проверка календаря и прогресса
    def test_dashboard_progress(self):
        yesterday = self.today - timedelta(days=1)

        HabitCompletion.objects.create(
            habit=self.habit,
            date=yesterday,
        )

        response = self.client.get(
            reverse("dashboard"),
            {"date": yesterday.isoformat()},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["progress"], 100)

        response = self.client.get(
            reverse("dashboard"),
            {"date": self.today.isoformat()},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["progress"], 0)