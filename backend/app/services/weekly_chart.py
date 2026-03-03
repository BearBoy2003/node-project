from __future__ import annotations

from typing import Sequence

import plotly.graph_objects as go

from backend.app.models.daily_checkin import DailyCheckin
from backend.app.schemas.habit_logs import WeeklyHabitProgress
from shared.habits import translate_habit_title

DAY_LABELS = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
CANVAS_BG = "#F7F3ED"
PANEL_BG = "#FFFCF7"
GRID = "#E8E0D3"
TEXT = "#1E2421"
MUTED = "#7C837C"
TRACK = "#ECE4D8"
MOOD = "#2D7A6C"
MOOD_FILL = "rgba(45, 122, 108, 0.10)"
ENERGY = "#D28933"
ENERGY_FILL = "rgba(210, 137, 51, 0.10)"
BAR = "#9AB77A"


def _shorten_label(text: str, *, limit: int = 22) -> str:
    cleaned = translate_habit_title(text)
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 1].rstrip() + "…"


def _build_habit_series(
    habits: Sequence[WeeklyHabitProgress],
) -> tuple[list[str], list[str], list[float], list[str]]:
    ordered = sorted(
        (item for item in habits if item.tracked_days > 0),
        key=lambda item: (item.completion_ratio, item.completed_days, item.title),
        reverse=True,
    )[:6]

    labels = [_shorten_label(item.title) for item in ordered]
    full_labels = [translate_habit_title(item.title) for item in ordered]
    ratios = [item.completion_ratio for item in ordered]
    progress_labels = [
        f"{item.completed_days}/{item.tracked_days} дн. • {round(item.completion_ratio * 100)}%"
        for item in ordered
    ]
    return labels, full_labels, ratios, progress_labels


def _apply_base_layout(fig: go.Figure, *, width: int, height: int, margin_left: int = 56) -> None:
    fig.update_layout(
        width=width,
        height=height,
        paper_bgcolor=CANVAS_BG,
        plot_bgcolor=PANEL_BG,
        margin={"l": margin_left, "r": 42, "t": 42, "b": 40},
        font={"family": "Inter, Segoe UI, Arial", "size": 14, "color": TEXT},
        showlegend=True,
        bargap=0.56,
        barmode="overlay",
        hovermode=False,
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "right",
            "x": 1.0,
            "font": {"size": 12, "color": MUTED},
        },
    )


def build_weekly_summary_chart(
    *,
    checkins: Sequence[DailyCheckin],
    habits: Sequence[WeeklyHabitProgress],
) -> bytes:
    if checkins:
        mood_by_day: dict[int, int] = {checkin.checkin_date.weekday(): checkin.mood_score for checkin in checkins}
        energy_by_day: dict[int, int] = {
            checkin.checkin_date.weekday(): checkin.energy_score for checkin in checkins
        }
        mood_values = [mood_by_day.get(index) for index in range(7)]
        energy_values = [energy_by_day.get(index) for index in range(7)]
        mood_text_positions = [
            "bottom center" if value is not None and value >= 5 else "top center"
            for value in mood_values
        ]
        energy_text_positions = [
            "top center" if value is not None and value <= 1 else "bottom center"
            for value in energy_values
        ]
        x_positions = list(range(7))
        mood_x: list[float] = []
        energy_x: list[float] = []
        for index in range(7):
            has_mood = mood_values[index] is not None
            has_energy = energy_values[index] is not None
            if has_mood and has_energy:
                mood_x.append(index - 0.08)
                energy_x.append(index + 0.08)
            else:
                mood_x.append(float(index))
                energy_x.append(float(index))

        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=mood_x,
                y=mood_values,
                mode="lines+markers+text",
                line={"color": MOOD, "width": 4, "shape": "spline", "smoothing": 0.7},
                marker={"size": 9, "color": PANEL_BG, "line": {"width": 3, "color": MOOD}},
                fill="tozeroy",
                fillcolor=MOOD_FILL,
                text=[str(value) if value is not None else "" for value in mood_values],
                textposition=mood_text_positions,
                textfont={"size": 11, "color": MOOD},
                customdata=DAY_LABELS,
                hovertemplate="%{customdata}<br>Настроение: %{y}<extra></extra>",
                name="Настроение",
                connectgaps=False,
            )
        )
        fig.add_trace(
            go.Scatter(
                x=energy_x,
                y=energy_values,
                mode="lines+markers+text",
                line={"color": ENERGY, "width": 4, "shape": "spline", "smoothing": 0.7},
                marker={"size": 9, "color": PANEL_BG, "line": {"width": 3, "color": ENERGY}},
                fill="tozeroy",
                fillcolor=ENERGY_FILL,
                text=[str(value) if value is not None else "" for value in energy_values],
                textposition=energy_text_positions,
                textfont={"size": 11, "color": ENERGY},
                customdata=DAY_LABELS,
                hovertemplate="%{customdata}<br>Энергия: %{y}<extra></extra>",
                name="Энергия",
                connectgaps=False,
            )
        )
        fig.update_xaxes(
            range=[-0.2, 6.2],
            tickmode="array",
            tickvals=x_positions,
            ticktext=DAY_LABELS,
            showgrid=False,
            zeroline=False,
            showline=False,
            tickfont={"size": 13, "color": MUTED},
            title_text="Дни недели",
            title_font={"size": 12, "color": MUTED},
        )
        fig.update_yaxes(
            range=[0.7, 5.45],
            tickmode="array",
            tickvals=[1, 2, 3, 4, 5],
            showline=False,
            zeroline=False,
            gridcolor=GRID,
            griddash="dot",
            gridwidth=1,
            tickfont={"size": 12, "color": MUTED},
            title_text="Оценка",
            title_font={"size": 12, "color": MUTED},
        )
        _apply_base_layout(fig, width=960, height=320)
        return fig.to_image(format="png", scale=2)

    labels, full_labels, ratios, progress_labels = _build_habit_series(habits)
    if not labels:
        return b""

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=[1.0] * len(labels),
            y=labels,
            orientation="h",
            marker={"color": TRACK, "line": {"width": 0}},
            hoverinfo="skip",
            name="План",
        )
    )
    fig.add_trace(
        go.Bar(
            x=ratios,
            y=labels,
            orientation="h",
            marker={"color": BAR, "line": {"width": 0}},
            text=progress_labels,
            textposition="outside",
            textfont={"size": 11, "color": TEXT},
            customdata=full_labels,
            hovertemplate="%{customdata}<br>Прогресс: %{x:.0%}<extra></extra>",
            name="Факт",
        )
    )
    fig.update_xaxes(
        range=[0, 1.1],
        tickmode="array",
        tickvals=[0, 0.25, 0.5, 0.75, 1.0],
        ticktext=["0%", "25%", "50%", "75%", "100%"],
        showgrid=True,
        gridcolor=GRID,
        griddash="dot",
        gridwidth=1,
        zeroline=False,
        showline=False,
        tickfont={"size": 12, "color": MUTED},
        title_text="Прогресс за неделю",
        title_font={"size": 12, "color": MUTED},
    )
    fig.update_yaxes(
        autorange="reversed",
        showgrid=False,
        tickfont={"size": 13, "color": TEXT},
        title_text="Привычки",
        title_font={"size": 12, "color": MUTED},
    )
    _apply_base_layout(fig, width=960, height=120 + len(labels) * 58, margin_left=170)
    return fig.to_image(format="png", scale=2)
