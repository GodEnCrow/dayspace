from django.urls import path

from .views import entertainment_action


urlpatterns = [
    path(
        "action/",
        entertainment_action,
        name="entertainment-action",
    ),
]