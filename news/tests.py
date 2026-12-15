from datetime import date, timedelta
from unittest.mock import patch

import requests

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from accounts.models import Profile
from recommendations.services import get_recommended_news

from .models import Category, NewsSource, NewsArticle
from .services import fetch_source

from django.core.cache import cache
from django.urls import reverse

from .views import (
    REFRESH_LOCK_KEY,
    REFRESH_COOLDOWN_KEY,
)

TEST_RSS = b"""
<rss version="2.0">
    <channel>
        <title>Test RSS</title>
        <link>https://example.com</link>
        <description>Test feed</description>

        <item>
            <title>Test science article</title>
            <link>https://example.com/news/1</link>
            <pubDate>
                Mon, 14 Dec 2026 10:00:00 GMT
            </pubDate>
        </item>
    </channel>
</rss>
"""


class NewsTests(TestCase):

    def setUp(self):
        self.science = Category.objects.create(
            name="Наука",
            slug="science",
        )

        self.sport = Category.objects.create(
            name="Спорт",
            slug="sport",
        )

        self.source = NewsSource.objects.create(
            name="Test source",
            rss_url="https://example.com/rss",
            category=self.science,
        )

        self.sport_source = NewsSource.objects.create(
            name="Test sport source",
            rss_url="https://example.com/sport/rss",
            category=self.sport,
        )

    @patch("news.services.requests.get")
    def test_fetch_without_duplicates(self, mock_get):

        mock_get.return_value.content = TEST_RSS

        first_result = fetch_source(self.source)
        second_result = fetch_source(self.source)

        self.assertEqual(first_result, 1)
        self.assertEqual(second_result, 0)

        self.assertEqual(
            NewsArticle.objects.count(),
            1,
        )

        self.source.refresh_from_db()

        self.assertIsNotNone(
            self.source.last_success
        )

        self.assertEqual(
            self.source.last_error,
            "",
        )

    @patch("news.services.requests.get")
    def test_unavailable_source(self, mock_get):

        NewsArticle.objects.create(
            source=self.source,
            category=self.science,
            title="Previously loaded article",
            url="https://example.com/old",
        )

        mock_get.side_effect = requests.Timeout(
            "Connection timeout"
        )

        result = fetch_source(self.source)

        self.assertIsNone(result)

        self.source.refresh_from_db()

        self.assertTrue(self.source.last_error)

        self.assertEqual(
            NewsArticle.objects.count(),
            1,
        )

    def test_news_recommendations(self):

        user = User.objects.create_user(
            username="newsuser",
            password="TestPassword123!",
        )

        profile = Profile.objects.create(
            user=user,
            birth_date=date(2000, 1, 1),
        )

        profile.interests.add(self.science)

        science_article = NewsArticle.objects.create(
            source=self.source,
            category=self.science,
            title="Science article",
            url="https://example.com/science",
            published_at=(
                timezone.now() - timedelta(days=1)
            ),
        )

        sport_article = NewsArticle.objects.create(
            source=self.sport_source,
            category=self.sport,
            title="Sport article",
            url="https://example.com/sport",
            published_at=timezone.now(),
        )

        articles = list(
            get_recommended_news(user)
        )

        self.assertEqual(
            articles[0].id,
            science_article.id,
        )

        self.assertEqual(articles[0].score, 5)

        # Пользователь изменил интересы
        profile.interests.set([self.sport])

        articles = list(
            get_recommended_news(user)
        )

        self.assertEqual(
            articles[0].id,
            sport_article.id,
        )

class NewsRefreshTests(TestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username="refresh_user",
            password="TestPassword123!",
        )

        self.client.force_login(self.user)

        self.url = reverse("news-refresh")

        self.category = Category.objects.create(
            name="Технологии",
            slug="technology",
        )

        self.source = NewsSource.objects.create(
            name="Test source",
            rss_url="https://example.com/rss",
            category=self.category,
        )

        self.cache_keys = [
            REFRESH_LOCK_KEY,
            REFRESH_COOLDOWN_KEY,
        ]

        cache.delete_many(self.cache_keys)

        self.addCleanup(
            cache.delete_many,
            self.cache_keys,
        )

    # 1. Успешное обновление
    @patch("news.services.fetch_source")
    def test_successful_refresh(self, mock_fetch):

        mock_fetch.return_value = 3

        response = self.client.post(
            self.url,
            {
                "date": "2026-12-15",
                "category": "technology",
            },
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertEqual(
            response.url,
            "/?date=2026-12-15&category=technology#news",
        )

        notice = self.client.session[
            "news_refresh_notice"
        ]

        self.assertEqual(
            notice["level"],
            "success",
        )

        self.assertIn(
            "Добавлено публикаций: 3",
            notice["text"],
        )

        mock_fetch.assert_called_once()

    # 2. Частичная недоступность источников
    @patch("news.services.fetch_source")
    def test_partial_failure(self, mock_fetch):

        NewsSource.objects.create(
            name="Second source",
            rss_url="https://example.com/second/rss",
            category=self.category,
        )

        mock_fetch.side_effect = [4, None]

        self.client.post(self.url)

        notice = self.client.session[
            "news_refresh_notice"
        ]

        self.assertEqual(
            notice["level"],
            "warning",
        )

        self.assertIn(
            "Недоступных источников: 1",
            notice["text"],
        )

        self.assertEqual(
            mock_fetch.call_count,
            2,
        )

    # 3. Все источники недоступны
    @patch("news.services.fetch_source")
    def test_all_sources_unavailable(self, mock_fetch):

        mock_fetch.return_value = None

        NewsArticle.objects.create(
            source=self.source,
            category=self.category,
            title="Previously loaded article",
            url="https://example.com/old",
        )

        self.client.post(self.url)

        notice = self.client.session[
            "news_refresh_notice"
        ]

        self.assertEqual(
            notice["level"],
            "warning",
        )

        self.assertIn(
            "Не удалось обновить новости",
            notice["text"],
        )

        self.assertEqual(
            NewsArticle.objects.count(),
            1,
        )

    # 4. Защита от слишком частого обновления
    @patch("news.services.fetch_source")
    def test_refresh_cooldown(self, mock_fetch):

        mock_fetch.return_value = 0

        self.client.post(self.url)
        self.client.post(self.url)

        mock_fetch.assert_called_once()

        notice = self.client.session[
            "news_refresh_notice"
        ]

        self.assertIn(
            "недавно обновлялись",
            notice["text"],
        )

    # 5. Защита от одновременного обновления
    @patch("news.services.fetch_source")
    def test_refresh_lock(self, mock_fetch):

        cache.set(
            REFRESH_LOCK_KEY,
            True,
            timeout=300,
        )

        self.client.post(self.url)

        mock_fetch.assert_not_called()

        notice = self.client.session[
            "news_refresh_notice"
        ]

        self.assertIn(
            "уже обновляются",
            notice["text"],
        )

    # 6. Запрет GET-запроса
    def test_get_not_allowed(self):

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            405,
        )

    # 7. Запрет обновления без авторизации
    @patch("news.services.fetch_source")
    def test_unauthenticated_refresh(self, mock_fetch):

        self.client.logout()

        response = self.client.post(self.url)

        self.assertEqual(
            response.status_code,
            302,
        )

        mock_fetch.assert_not_called()

    # 8. Отсутствие активных источников
    @patch("news.services.fetch_source")
    def test_no_active_sources(self, mock_fetch):

        self.source.is_active = False

        self.source.save(
            update_fields=["is_active"]
        )

        self.client.post(self.url)

        mock_fetch.assert_not_called()

        notice = self.client.session[
            "news_refresh_notice"
        ]

        self.assertIn(
            "Нет активных источников",
            notice["text"],
        )