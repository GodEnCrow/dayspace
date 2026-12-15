from datetime import date, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from news.models import Category

from .models import Profile


class AccountsTests(TestCase):

    def registration_data(self):
        return {
            "username": "testuser",
            "first_name": "Тест",
            "birth_date": "2000-05-15",
            "password1": "StrongTestPassword123!",
            "password2": "StrongTestPassword123!",
        }

    def test_registration(self):
        response = self.client.post(
            reverse("register"),
            self.registration_data(),
        )

        self.assertRedirects(
            response,
            reverse("dashboard"),
        )

        user = User.objects.get(username="testuser")

        self.assertTrue(
            user.check_password("StrongTestPassword123!")
        )

        self.assertTrue(
            Profile.objects.filter(user=user).exists()
        )

        self.assertEqual(
            user.profile.birth_date,
            date(2000, 5, 15),
        )

    def test_future_birth_date(self):
        data = self.registration_data()

        data["birth_date"] = (
            timezone.localdate() + timedelta(days=1)
        ).isoformat()

        response = self.client.post(
            reverse("register"),
            data,
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            User.objects.filter(
                username="testuser"
            ).exists()
        )

    def test_dashboard_requires_login(self):
        response = self.client.get(
            reverse("dashboard")
        )

        self.assertRedirects(
            response,
            reverse("login") + "?next=/",
        )

    def test_login_and_logout(self):
        User.objects.create_user(
            username="testuser",
            password="StrongTestPassword123!",
        )

        response = self.client.post(
            reverse("login"),
            {
                "username": "testuser",
                "password": "StrongTestPassword123!",
            },
        )

        self.assertRedirects(
            response,
            reverse("dashboard"),
        )

        response = self.client.post(reverse("logout"))

        self.assertRedirects(
            response,
            reverse("login"),
        )

        self.assertNotIn(
            "_auth_user_id",
            self.client.session,
        )

class ProfileTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="profileuser",
            first_name="Тест",
            password="TestPassword123!",
        )

        self.profile = Profile.objects.create(
            user=self.user,
            birth_date=date(2000, 2, 28),
        )

        self.category = Category.objects.create(
            name="Наука",
            slug="science",
        )

        self.client.force_login(self.user)

    def test_zodiac_sign(self):
        self.assertEqual(
            self.profile.zodiac_sign,
            "Рыбы",
        )

        self.profile.birth_date = date(2000, 3, 21)

        self.assertEqual(
            self.profile.zodiac_sign,
            "Овен",
        )

    def test_update_profile(self):
        response = self.client.post(
            reverse("profile"),
            {
                "first_name": "Новое имя",
                "birth_date": "2001-05-15",
                "interests": [self.category.id],
            },
        )

        self.assertRedirects(
            response,
            reverse("profile"),
        )

        self.user.refresh_from_db()
        self.profile.refresh_from_db()

        self.assertEqual(
            self.user.first_name,
            "Новое имя",
        )

        self.assertEqual(
            self.profile.birth_date,
            date(2001, 5, 15),
        )

        self.assertTrue(
            self.profile.interests.filter(
                id=self.category.id
            ).exists()
        )

    def test_invalid_birth_date(self):
        tomorrow = timezone.localdate() + timedelta(days=1)

        response = self.client.post(
            reverse("profile"),
            {
                "first_name": "Тест",
                "birth_date": tomorrow.isoformat(),
            },
        )

        self.assertEqual(response.status_code, 200)

        self.profile.refresh_from_db()

        self.assertEqual(
            self.profile.birth_date,
            date(2000, 2, 28),
        )