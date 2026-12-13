"""Точка запуска CLI-приложения Study Prep Analyzer."""

import argparse
from pathlib import Path
import sys

from app.analyzer import (
    add_efficiency_column,
    build_format_summary,
    build_subject_summary,
    detect_duration_outliers,
    generate_insights,
)
from app.loader import DataValidationError, clean_sessions, load_sessions
from app.visualizer import (
    save_interactive_scatter,
    save_score_histogram,
    save_subject_bar_chart,
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Анализатор подготовки к сессии: очистка CSV, сводки и графики."
    )
    parser.add_argument(
        "--input",
        default="data/study_sessions.csv",
        help="Путь к входному CSV-файлу (по умолчанию data/study_sessions.csv)",
    )
    parser.add_argument(
        "--output",
        default="output",
        help="Каталог для сохранения очищенных данных, сводок и графиков",
    )
    parser.add_argument(
        "--subject",
        default=None,
        help="Опциональный фильтр по одному предмету (например, Физика)",
    )
    return parser.parse_args(argv)


def run_pipeline(input_path: str, output_dir: str, subject_filter: str | None = None) -> int:
    try:
        raw_df = load_sessions(input_path)
        cleaned_df, stats = clean_sessions(raw_df)
    except (FileNotFoundError, DataValidationError) as exc:
        print(f"Ошибка входных данных: {exc}", file=sys.stderr)
        return 1

    if subject_filter:
        normalized = subject_filter.strip().lower().capitalize()
        cleaned_df = cleaned_df[cleaned_df["subject"] == normalized].copy()
        if cleaned_df.empty:
            print(f"По предмету «{normalized}» записей не найдено.", file=sys.stderr)
            return 1

    enriched_df = add_efficiency_column(cleaned_df)
    subject_summary = build_subject_summary(enriched_df)
    format_summary = build_format_summary(enriched_df)
    outliers = detect_duration_outliers(enriched_df)
    insights = generate_insights(enriched_df, subject_summary, format_summary, outliers)

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    enriched_df.to_csv(out_path / "cleaned_sessions.csv", index=False)
    subject_summary.to_csv(out_path / "subject_summary.csv", index=False)

    bar_file = save_subject_bar_chart(subject_summary, out_path / "subject_summary.png")
    hist_file = save_score_histogram(enriched_df, out_path / "score_distribution.png")
    html_file = save_interactive_scatter(enriched_df, out_path / "hours_vs_score.html")

    print("=== Отчёт по очистке данных ===")
    print(
        f"Исходных строк: {stats['initial_rows']} | "
        f"Дубликатов удалено: {stats['duplicates_removed']} | "
        f"Битых строк удалено: {stats['invalid_rows_removed']} | "
        f"Пропусков заполнено: {stats['missing_scores_filled']} | "
        f"Итоговых строк: {len(enriched_df)}"
    )

    print("\n=== Сводка по предметам ===")
    print(subject_summary.to_string(index=False))

    print("\n=== Сводка по формату подготовки ===")
    print(format_summary.to_string(index=False))

    print("\n=== Ключевые выводы ===")
    for idx, line in enumerate(insights, start=1):
        print(f"{idx}. {line}")

    print("\n=== Сохранено в каталог output ===")
    print(f"- {out_path / 'cleaned_sessions.csv'}")
    print(f"- {out_path / 'subject_summary.csv'}")
    print(f"- {bar_file}")
    print(f"- {hist_file}")
    print(f"- {html_file}")
    return 0


def main() -> None:
    args = parse_args()
    sys.exit(run_pipeline(args.input, args.output, args.subject))


if __name__ == "__main__":
    main()
