from django.urls import path

from .views import (
    feedback_view,
    adaptation_view,
    reset_view,
)


urlpatterns = [
    path(
        "feedback/<int:article_id>/",
        feedback_view,
        name="news-feedback",
    ),
    path(
        "",
        adaptation_view,
        name="adaptation",
    ),
    path(
        "reset/",
        reset_view,
        name="adaptation-reset",
    ),
]