"""Аналитика учебных сессий: метрики, сводки, выбросы и текстовые выводы."""

import pandas as pd


def add_efficiency_column(df: pd.DataFrame) -> pd.DataFrame:
    """Добавляет вычисляемый столбец points_per_hour (баллы за час подготовки)."""
    result = df.copy()
    result["points_per_hour"] = (result["score"] / result["hours"]).round(2)
    return result


def build_subject_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Строит сводку по предметам: число занятий, сумма часов, средний и макс. балл."""
    enriched = add_efficiency_column(df)
    summary = (
        enriched.groupby("subject", as_index=False)
        .agg(
            sessions=("session_id", "count"),
            total_hours=("hours", "sum"),
            avg_score=("score", "mean"),
            max_score=("score", "max"),
            avg_efficiency=("points_per_hour", "mean"),
        )
        .sort_values("total_hours", ascending=False)
        .reset_index(drop=True)
    )
    for col in ("total_hours", "avg_score", "max_score", "avg_efficiency"):
        summary[col] = summary[col].round(2)
    return summary


def build_format_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Строит сводку по формату подготовки (задачи, теория, практика, пробник)."""
    summary = (
        df.groupby("format", as_index=False)
        .agg(
            sessions=("session_id", "count"),
            total_hours=("hours", "sum"),
            avg_score=("score", "mean"),
        )
        .sort_values("avg_score", ascending=False)
        .reset_index(drop=True)
    )
    summary["total_hours"] = summary["total_hours"].round(2)
    summary["avg_score"] = summary["avg_score"].round(2)
    return summary


def detect_duration_outliers(df: pd.DataFrame) -> pd.DataFrame:
    """Находит аномально длинные или короткие учебные сессии по правилу IQR."""
    if len(df) < 4:
        return df.iloc[0:0].copy()

    q1 = df["hours"].quantile(0.25)
    q3 = df["hours"].quantile(0.75)
    iqr = q3 - q1
    low = q1 - 1.5 * iqr
    high = q3 + 1.5 * iqr
    return df[(df["hours"] < low) | (df["hours"] > high)].copy()


def generate_insights(
    df: pd.DataFrame,
    subject_summary: pd.DataFrame,
    format_summary: pd.DataFrame,
    outliers: pd.DataFrame,
) -> list[str]:
    """Формирует 4–5 предметных текстовых выводов по результатам анализа."""
    total_hours = df["hours"].sum()
    avg_score = df["score"].mean()

    top_hours_row = subject_summary.iloc[0]
    weakest_row = subject_summary.sort_values("avg_score", ascending=True).iloc[0]
    best_format_row = format_summary.iloc[0]

    insights = [
        f"Всего учтено {len(df)} учебных сессий общей длительностью {total_hours:.1f} ч "
        f"(средний результат — {avg_score:.1f} баллов).",
        f"Больше всего времени уделено предмету «{top_hours_row['subject']}»: "
        f"{top_hours_row['total_hours']:.1f} ч за {int(top_hours_row['sessions'])} сессий.",
        f"Зона риска — предмет «{weakest_row['subject']}» со средним баллом "
        f"{weakest_row['avg_score']:.1f}; стоит усилить практику перед экзаменом.",
        f"Самый результативный формат занятий — «{best_format_row['format']}» "
        f"(средний балл {best_format_row['avg_score']:.1f}).",
    ]

    if not outliers.empty:
        max_row = outliers.sort_values("hours", ascending=False).iloc[0]
        insights.append(
            f"Обнаружено аномальных сессий по длительности (IQR): {len(outliers)} "
            f"(максимум — {max_row['hours']:.1f} ч по предмету «{max_row['subject']}»)."
        )
    else:
        insights.append("Явных выбросов по длительности учебных сессий не выявлено.")

    return insights
