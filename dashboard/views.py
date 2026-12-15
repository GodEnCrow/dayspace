import calendar
from datetime import date, timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Max
from django.shortcuts import render
from django.utils import timezone

from habits.models import Habit, HabitCompletion

from news.models import Category, NewsSource

from recommendations.services import get_recommended_news

from entertainment.services import get_daily_entertainment

@login_required
def dashboard_view(request):
    today = timezone.localdate()

    # Получаем выбранную дату
    try:
        selected_date = date.fromisoformat(
            request.GET.get("date", today.isoformat())
        )

        if not 1900 <= selected_date.year <= 2100:
            raise ValueError

    except ValueError:
        selected_date = today

    # Начало и конец месяца
    first_day = selected_date.replace(day=1)

    days_in_month = calendar.monthrange(
        selected_date.year,
        selected_date.month,
    )[1]

    last_day = selected_date.replace(
        day=days_in_month
    )

    previous_month = (
        first_day - timedelta(days=1)
    ).replace(day=1)

    next_month = last_day + timedelta(days=1)

    # Активные привычки пользователя
    habits = list(
        Habit.objects.filter(
            user=request.user,
            is_active=True,
        )
    )

    # История выполнения выбранного дня
    completions = HabitCompletion.objects.filter(
        habit__user=request.user,
        date=selected_date,
    ).select_related("habit")

    completed_ids = {
        item.habit_id for item in completions
    }

    for habit in habits:
        habit.completed = habit.id in completed_ids

    total = len(habits)
    completed_count = sum(
        habit.completed for habit in habits
    )

    progress = (
        round(completed_count / total * 100)
        if total else 0
    )

    # Количество отметок за каждый день месяца
    monthly_stats = HabitCompletion.objects.filter(
        habit__user=request.user,
        date__range=(first_day, last_day),
    ).values("date").annotate(
        total=Count("id")
    )

    counts = {
        item["date"]: item["total"]
        for item in monthly_stats
    }

    # Формирование календарной сетки
    weeks = []

    for week in calendar.Calendar().monthdatescalendar(
        selected_date.year,
        selected_date.month,
    ):
        weeks.append([
            {
                "date": day,
                "in_month": day.month == selected_date.month,
                "selected": day == selected_date,
                "is_today": day == today,
                "count": counts.get(day, 0),
            }
            for day in week
        ])

    selected_category = request.GET.get(
        "category",
        "",
    )


    context = {
        "today": today,
        "selected_date": selected_date,
        "is_future": selected_date > today,
        "previous_month": previous_month,
        "next_month": next_month,
        "can_go_back": first_day > date(1900, 1, 1),
        "can_go_forward": next_month.year <= 2100,
        "weeks": weeks,
        "habits": habits,
        "total": total,
        "completed_count": completed_count,
        "progress": progress,
        "completions": completions,
                "articles": get_recommended_news(
            request.user,
            category_slug=selected_category,
        ),
        "categories": Category.objects.all(),
        "selected_category": selected_category,
        "unavailable_sources": NewsSource.objects.filter(
            is_active=True,
        ).exclude(last_error=""),
        "news_loaded": NewsSource.objects.filter(
            is_active=True,
            last_success__isnull=False,
        ).exists(),
        "last_news_update": NewsSource.objects.filter(
            is_active=True,
        ).aggregate(
            latest=Max("last_success")
        )["latest"],
        "news_refresh_notice": request.session.pop(
            "news_refresh_notice",
            None,
        ),
        "entertainment": get_daily_entertainment(
            request.user,
            selected_date,
        ),
    }

    return render(
        request,
        "dashboard/index.html",
        context,
    )