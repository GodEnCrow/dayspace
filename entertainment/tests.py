from datetime import date, timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Profile

from .models import DailyEntertainment
from .content import AFFIRMATIONS, TAROT_CARDS
from .services import (
    get_affirmation,
    get_horoscope,
    get_daily_entertainment,
    draw_tarot,
    roll_dice,
)


class EntertainmentTests(TestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username="entertainment_user",
            password="TestPassword123!",
        )

        self.other_user = User.objects.create_user(
            username="other_user",
            password="TestPassword123!",
        )

        Profile.objects.create(
            user=self.user,
            birth_date=date(2000, 2, 28),
        )

        self.today = timezone.localdate()

        self.url = reverse(
            "entertainment-action"
        )

        self.client.force_login(self.user)

    # 1. Стабильность установки дня
    def test_affirmation(self):

        first = get_affirmation(self.today)
        second = get_affirmation(self.today)

        self.assertEqual(first, second)
        self.assertIn(first, AFFIRMATIONS)

    # 2. Гороскоп для знака зодиака
    def test_horoscope(self):

        first = get_horoscope(
            "Рыбы", self.today
        )

        second = get_horoscope(
            "Рыбы", self.today
        )

        self.assertEqual(first, second)

        self.assertIn(
            "воображение и творческие занятия",
            first,
        )

        self.assertIsNone(
            get_horoscope(None, self.today)
        )

    # 3. До действия пользователя результатов нет
    def test_initial_state(self):

        result = get_daily_entertainment(
            self.user,
            self.today,
        )

        self.assertEqual(
            result["tarot_card"],
            "",
        )

        self.assertIsNone(
            result["dice_result"]
        )

        self.assertEqual(
            DailyEntertainment.objects.count(),
            0,
        )

    # 4. Повторное вытягивание карты
    @patch(
        "entertainment.services.random.choice",
        return_value="Маг",
    )
    def test_tarot_persistence(self, mock_choice):

        first = draw_tarot(
            self.user, self.today
        )

        second = draw_tarot(
            self.user, self.today
        )

        self.assertEqual(first, "Маг")
        self.assertEqual(first, second)
        self.assertIn(first, TAROT_CARDS)

        mock_choice.assert_called_once()

        self.assertEqual(
            DailyEntertainment.objects.count(),
            1,
        )

    # 5. Повторный бросок кубика
    @patch(
        "entertainment.services.random.randint",
        return_value=4,
    )
    def test_dice_persistence(self, mock_randint):

        first = roll_dice(
            self.user, self.today
        )

        second = roll_dice(
            self.user, self.today
        )

        self.assertEqual(first, 4)
        self.assertEqual(first, second)

        mock_randint.assert_called_once_with(1, 6)

    # 6. Карта и кубик сохраняются вместе
    def test_shared_daily_record(self):

        card = draw_tarot(
            self.user, self.today
        )

        dice = roll_dice(
            self.user, self.today
        )

        daily = DailyEntertainment.objects.get(
            user=self.user,
            date=self.today,
        )

        self.assertEqual(daily.tarot_card, card)
        self.assertEqual(daily.dice_result, dice)

        self.assertIn(dice, range(1, 7))

        self.assertEqual(
            DailyEntertainment.objects.count(),
            1,
        )

    # 7. Независимость дат и пользователей
    def test_date_and_user_isolation(self):

        tomorrow = self.today + timedelta(days=1)

        draw_tarot(self.user, self.today)
        roll_dice(self.user, tomorrow)

        roll_dice(
            self.other_user,
            self.today,
        )

        self.assertEqual(
            DailyEntertainment.objects.count(),
            3,
        )

        first_day = DailyEntertainment.objects.get(
            user=self.user,
            date=self.today,
        )

        other_day = DailyEntertainment.objects.get(
            user=self.user,
            date=tomorrow,
        )

        self.assertIsNone(first_day.dice_result)

        self.assertEqual(
            other_day.tarot_card,
            "",
        )

        self.assertEqual(
            DailyEntertainment.objects.get(
                user=self.other_user,
                date=self.today,
            ).tarot_card,
            "",
        )

    # 8. Действия через интерфейс и сохранение
    def test_entertainment_action(self):

        for action in ["tarot", "dice"]:

            response = self.client.post(
                self.url,
                {
                    "date": self.today.isoformat(),
                    "action": action,
                },
            )

            self.assertEqual(
                response.status_code,
                302,
            )

        response = self.client.get(
            reverse("dashboard"),
            {"date": self.today.isoformat()},
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        result = response.context["entertainment"]

        self.assertIn(
            result["tarot_card"],
            TAROT_CARDS,
        )

        self.assertIn(
            result["dice_result"],
            range(1, 7),
        )

    # 9. Некорректные запросы
    def test_invalid_requests(self):

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code, 405
        )

        for invalid_date in [
            "invalid",
            "2026-02-30",
            "2101-01-01",
        ]:

            response = self.client.post(
                self.url,
                {
                    "date": invalid_date,
                    "action": "dice",
                },
            )

            self.assertEqual(
                response.status_code,
                400,
            )

        response = self.client.post(
            self.url,
            {
                "date": self.today.isoformat(),
                "action": "unknown",
            },
        )

        self.assertEqual(
            response.status_code,
            400,
        )

        self.assertEqual(
            DailyEntertainment.objects.count(),
            0,
        )

    # 10. Запрет действий без авторизации
    def test_unauthenticated_access(self):

        self.client.logout()

        response = self.client.post(
            self.url,
            {
                "date": self.today.isoformat(),
                "action": "dice",
            },
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertEqual(
            DailyEntertainment.objects.count(),
            0,
        )