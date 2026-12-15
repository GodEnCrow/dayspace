from django.urls import path

from .views import refresh_news_view


urlpatterns = [
    path(
        "refresh/",
        refresh_news_view,
        name="news-refresh",
    ),
]