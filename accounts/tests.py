from datetime import date, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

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