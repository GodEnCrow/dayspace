from django.contrib import admin
from django.urls import include, path


urlpatterns = [
    path("admin/", admin.site.urls),

    path("accounts/", include("accounts.urls")),

    path("api/", include("habits.urls")),

    path("news/", include("news.urls")),

    path(
        "recommendations/",
        include("recommendations.urls"),
    ),

    path(
        "entertainment/",
        include("entertainment.urls"),
    ),

    path("", include("dashboard.urls")),
]