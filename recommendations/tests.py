from datetime import date, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Profile
from news.models import Category, NewsSource, NewsArticle

from .models import NewsFeedback, AdaptationEvent
from .services import (
    save_feedback,
    get_adaptive_weight,
    get_category_weights,
    get_recommended_news,
)


class RecommendationTests(TestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            username="recommendation_user",
            password="TestPassword123!",
        )

        self.other_user = User.objects.create_user(
            username="other_user",
            password="TestPassword123!",
        )

        self.profile = Profile.objects.create(
            user=self.user,
            birth_date=date(2000, 5, 15),
        )

        self.science = Category.objects.create(
            name="Наука",
            slug="science",
        )

        self.sport = Category.objects.create(
            name="Спорт",
            slug="sport",
        )

        self.science_source = NewsSource.objects.create(
            name="Science source",
            rss_url="https://example.com/science/rss",
            category=self.science,
        )

        self.sport_source = NewsSource.objects.create(
            name="Sport source",
            rss_url="https://example.com/sport/rss",
            category=self.sport,
        )

        self.article = NewsArticle.objects.create(
            source=self.science_source,
            category=self.science,
            title="Science article",
            url="https://example.com/science/1",
            published_at=(
                timezone.now() - timedelta(days=1)
            ),
        )

        self.sport_article = NewsArticle.objects.create(
            source=self.sport_source,
            category=self.sport,
            title="Sport article",
            url="https://example.com/sport/1",
            published_at=timezone.now(),
        )

        self.profile.interests.add(self.science)

        self.client.force_login(self.user)

    # 1. Положительная оценка
    def test_positive_feedback(self):

        save_feedback(self.user, self.article, 1)

        self.assertEqual(
            get_adaptive_weight(
                self.user,
                self.science.id,
            ),
            2,
        )

    # 2. Отрицательная оценка
    def test_negative_feedback(self):

        save_feedback(self.user, self.article, -1)

        self.assertEqual(
            get_adaptive_weight(
                self.user,
                self.science.id,
            ),
            -2,
        )

    # 3. Повторная оценка не увеличивает вес
    def test_duplicate_feedback(self):

        save_feedback(self.user, self.article, 1)
        save_feedback(self.user, self.article, 1)

        self.assertEqual(
            NewsFeedback.objects.count(),
            1,
        )

        self.assertEqual(
            AdaptationEvent.objects.count(),
            1,
        )

        self.assertEqual(
            get_adaptive_weight(
                self.user,
                self.science.id,
            ),
            2,
        )

    # 4. Изменение и отмена оценки
    def test_change_and_cancel_feedback(self):

        save_feedback(self.user, self.article, 1)
        save_feedback(self.user, self.article, -1)

        self.assertEqual(
            get_adaptive_weight(
                self.user,
                self.science.id,
            ),
            -2,
        )

        event = AdaptationEvent.objects.first()

        self.assertEqual(event.old_weight, 2)
        self.assertEqual(event.new_weight, -2)

        save_feedback(self.user, self.article, 0)

        self.assertEqual(
            get_adaptive_weight(
                self.user,
                self.science.id,
            ),
            0,
        )

        self.assertEqual(
            NewsFeedback.objects.count(),
            0,
        )

    # 5. Изоляция пользователей
    def test_user_isolation(self):

        save_feedback(self.user, self.article, 1)

        save_feedback(
            self.other_user,
            self.article,
            -1,
        )

        self.assertEqual(
            get_adaptive_weight(
                self.user,
                self.science.id,
            ),
            2,
        )

        self.assertEqual(
            get_adaptive_weight(
                self.other_user,
                self.science.id,
            ),
            -2,
        )

    # 6. Изменение порядка публикаций
    def test_ranking_changes(self):

        self.profile.interests.add(self.sport)

        save_feedback(self.user, self.article, 1)

        articles = get_recommended_news(self.user)

        self.assertEqual(
            articles[0].id,
            self.article.id,
        )

        self.assertEqual(articles[0].score, 7)

        save_feedback(self.user, self.article, -1)

        articles = get_recommended_news(self.user)

        self.assertEqual(
            articles[0].id,
            self.sport_article.id,
        )

    # 7. Ограничение адаптивного веса
    def test_weight_limits(self):

        articles = []

        for number in range(6):

            article = NewsArticle.objects.create(
                source=self.science_source,
                category=self.science,
                title=f"Article {number}",
                url=f"https://example.com/test/{number}",
            )

            articles.append(article)

            save_feedback(self.user, article, 1)

        self.assertEqual(
            get_adaptive_weight(
                self.user,
                self.science.id,
            ),
            10,
        )

        save_feedback(self.user, articles[0], 0)

        self.assertEqual(
            get_adaptive_weight(
                self.user,
                self.science.id,
            ),
            10,
        )

        save_feedback(self.user, articles[1], 0)

        self.assertEqual(
            get_adaptive_weight(
                self.user,
                self.science.id,
            ),
            8,
        )

        for article in articles:
            save_feedback(self.user, article, -1)

        self.assertEqual(
            get_adaptive_weight(
                self.user,
                self.science.id,
            ),
            -10,
        )

    # 8. Сброс адаптации
    def test_reset(self):

        save_feedback(self.user, self.article, 1)

        save_feedback(
            self.other_user,
            self.article,
            1,
        )

        response = self.client.post(
            reverse("adaptation-reset")
        )

        self.assertRedirects(
            response,
            reverse("adaptation"),
        )

        self.assertFalse(
            NewsFeedback.objects.filter(
                user=self.user
            ).exists()
        )

        self.assertFalse(
            AdaptationEvent.objects.filter(
                user=self.user
            ).exists()
        )

        self.assertTrue(
            self.profile.interests.filter(
                id=self.science.id
            ).exists()
        )

        self.assertEqual(
            get_adaptive_weight(
                self.other_user,
                self.science.id,
            ),
            2,
        )

    # 9. Фильтрация новостей
    def test_category_filter(self):

        articles = get_recommended_news(
            self.user,
            category_slug="sport",
        )

        self.assertEqual(len(articles), 1)

        self.assertEqual(
            articles[0].id,
            self.sport_article.id,
        )

    # 10. Проверка обработки POST-запросов
    def test_feedback_view(self):

        url = reverse(
            "news-feedback",
            args=[self.article.id],
        )

        response = self.client.get(url)
        self.assertEqual(response.status_code, 405)

        response = self.client.post(
            url,
            {"reaction": "100"},
        )

        self.assertEqual(response.status_code, 400)

        response = self.client.post(
            url,
            {"reaction": "1"},
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            NewsFeedback.objects.filter(
                user=self.user,
                article=self.article,
                reaction=1,
            ).exists()
        )

        self.client.logout()

        response = self.client.post(
            url,
            {"reaction": "-1"},
        )

        self.assertEqual(response.status_code, 302)

        self.assertEqual(
            NewsFeedback.objects.get(
                user=self.user,
                article=self.article,
            ).reaction,
            1,
        )