import hashlib
import random

from .content import (
    AFFIRMATIONS,
    ZODIAC_THEMES,
    HOROSCOPE_TEMPLATES,
    TAROT_CARDS,
)
from .models import DailyEntertainment


def stable_choice(items, key):
    digest = hashlib.sha256(
        key.encode("utf-8")
    ).hexdigest()

    index = int(digest, 16) % len(items)

    return items[index]


def get_affirmation(selected_date):
    return stable_choice(
        AFFIRMATIONS,
        selected_date.isoformat(),
    )


def get_horoscope(zodiac_sign, selected_date):

    if zodiac_sign not in ZODIAC_THEMES:
        return None

    key = (
        f"{zodiac_sign}:"
        f"{selected_date.isoformat()}"
    )

    template = stable_choice(
        HOROSCOPE_TEMPLATES,
        key,
    )

    return template.format(
        theme=ZODIAC_THEMES[zodiac_sign]
    )


def draw_tarot(user, selected_date):

    daily, _ = DailyEntertainment.objects.get_or_create(
        user=user,
        date=selected_date,
    )

    if not daily.tarot_card:

        card = random.choice(
            list(TAROT_CARDS)
        )

        DailyEntertainment.objects.filter(
            pk=daily.pk,
            tarot_card="",
        ).update(tarot_card=card)

        daily.refresh_from_db()

    return daily.tarot_card


def roll_dice(user, selected_date):

    daily, _ = DailyEntertainment.objects.get_or_create(
        user=user,
        date=selected_date,
    )

    if daily.dice_result is None:

        result = random.randint(1, 6)

        DailyEntertainment.objects.filter(
            pk=daily.pk,
            dice_result__isnull=True,
        ).update(dice_result=result)

        daily.refresh_from_db()

    return daily.dice_result


def get_daily_entertainment(user, selected_date):

    profile = getattr(user, "profile", None)

    zodiac_sign = (
        profile.zodiac_sign
        if profile else None
    )

    daily = DailyEntertainment.objects.filter(
        user=user,
        date=selected_date,
    ).first()

    tarot_card = daily.tarot_card if daily else ""

    dice_result = (
        daily.dice_result if daily else None
    )

    return {
        "affirmation": get_affirmation(selected_date),

        "zodiac_sign": zodiac_sign,

        "horoscope": get_horoscope(
            zodiac_sign,
            selected_date,
        ),

        "tarot_card": tarot_card,

        "tarot_description": TAROT_CARDS.get(
            tarot_card, ""
        ),

        "dice_result": dice_result,
    }