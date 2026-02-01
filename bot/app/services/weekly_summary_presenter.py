from datetime import date

MONTHS_RU = {
    1: "янв",
    2: "фев",
    3: "мар",
    4: "апр",
    5: "мая",
    6: "июн",
    7: "июл",
    8: "авг",
    9: "сен",
    10: "окт",
    11: "ноя",
    12: "дек",
}


def format_summary_date(value: str | date) -> str:
    value_date = value if isinstance(value, date) else date.fromisoformat(value)
    return f"{value_date.day:02d} {MONTHS_RU[value_date.month]}"


def build_weekly_summary_message(summary: dict) -> str:
    week_start = format_summary_date(summary["week_start"])
    week_end = format_summary_date(summary["week_end"])
    ratio_percent = round(summary["habit_completion_ratio"] * 100)
    checkin_count = summary["checkin_count"]
    active_habit_count = summary["active_habit_count"]
    completed_habit_days = summary["completed_habit_days"]

    stats_line = (
        f"Check-in: <b>{checkin_count}</b>  •  "
        f"Привычки: <b>{completed_habit_days}</b>  •  "
        f"Прогресс: <b>{ratio_percent}%</b>"
    )
    if active_habit_count == 0:
        stats_line = f"Check-in: <b>{checkin_count}</b>  •  Привычки пока не настроены"

    return (
        f"<b>{week_start} - {week_end}</b>\n\n"
        f"{stats_line}\n\n"
        f"{summary['summary_text']}"
    )
