"""Построение статических (Matplotlib PNG) и интерактивных (Plotly HTML) графиков."""

from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px


def save_subject_bar_chart(subject_summary: pd.DataFrame, output_path: str | Path) -> Path:
    """Сохраняет столбчатую диаграмму часов и среднего балла по предметам в PNG."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))

    axes[0].bar(subject_summary["subject"], subject_summary["total_hours"], color="#3b7ea1")
    axes[0].set_title("Часы подготовки по предметам")
    axes[0].set_ylabel("Часы")
    axes[0].tick_params(axis="x", rotation=25)
    axes[0].grid(axis="y", linestyle="--", alpha=0.4)

    axes[1].bar(subject_summary["subject"], subject_summary["avg_score"], color="#4e9a6d")
    axes[1].set_title("Средний балл по предметам")
    axes[1].set_ylabel("Баллы (0–100)")
    axes[1].set_ylim(0, 100)
    axes[1].tick_params(axis="x", rotation=25)
    axes[1].grid(axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def save_score_histogram(df: pd.DataFrame, output_path: str | Path) -> Path:
    """Сохраняет гистограмму распределения баллов в PNG."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    ax.hist(df["score"].dropna(), bins=8, color="#5c7fa3", edgecolor="white")
    ax.set_title("Распределение результатов учебных сессий")
    ax.set_xlabel("Баллы")
    ax.set_ylabel("Количество сессий")
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def save_interactive_scatter(df: pd.DataFrame, output_path: str | Path) -> Path:
    """Сохраняет интерактивный Plotly-график зависимости балла от часов в HTML."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    plot_df = df.copy()
    plot_df["date_str"] = plot_df["date"].dt.strftime("%Y-%m-%d")

    fig = px.scatter(
        plot_df,
        x="hours",
        y="score",
        color="subject",
        symbol="format",
        hover_data=["date_str", "format", "points_per_hour"],
        title="Подготовка и результат: часы сессии против балла",
        labels={
            "hours": "Длительность сессии (ч)",
            "score": "Результат (баллы)",
            "subject": "Предмет",
            "format": "Формат",
            "date_str": "Дата",
            "points_per_hour": "Баллов/час",
        },
    )
    fig.update_traces(marker=dict(size=11, opacity=0.88))
    fig.write_html(str(out), include_plotlyjs="cdn")
    return out
