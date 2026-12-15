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