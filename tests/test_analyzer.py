"""Автоматические тесты загрузки, очистки, аналитики и обработки ошибок."""

from pathlib import Path
import pandas as pd
import pytest

from app.analyzer import (
    add_efficiency_column,
    build_format_summary,
    build_subject_summary,
    detect_duration_outliers,
)
from app.loader import DataValidationError, clean_sessions, load_sessions
from main import run_pipeline


def _sample_raw_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"session_id": 1, "date": "2026-11-01", "subject": " физика ", "hours": "2.0", "score": "60", "format": "Задачи"},
            {"session_id": 2, "date": "2026-11-02", "subject": "ФИЗИКА", "hours": "3.0", "score": None, "format": "пробник"},
            {"session_id": 2, "date": "2026-11-02", "subject": "ФИЗИКА", "hours": "3.0", "score": "75", "format": "пробник"},
            {"session_id": 3, "date": "2026-11-03", "subject": "Матанализ", "hours": "abc", "score": "70", "format": "теория"},
            {"session_id": 4, "date": "2026-11-04", "subject": "Матанализ", "hours": "2.5", "score": None, "format": "задачи"},
        ]
    )


def test_clean_sessions_normalizes_deduplicates_and_fills_missing():
    cleaned, stats = clean_sessions(_sample_raw_df())

    assert stats["duplicates_removed"] == 1
    assert stats["invalid_rows_removed"] == 1
    assert stats["missing_scores_filled"] == 1
    assert len(cleaned) == 3
    assert set(cleaned["subject"]) == {"Физика", "Матанализ"}
    assert cleaned["score"].isna().sum() == 0


def test_load_sessions_missing_file():
    with pytest.raises(FileNotFoundError):
        load_sessions("data/does_not_exist.csv")


def test_load_sessions_missing_columns(tmp_path: Path):
    bad_csv = tmp_path / "bad.csv"
    bad_csv.write_text("session_id,subject\n1,Физика\n", encoding="utf-8")
    with pytest.raises(DataValidationError):
        load_sessions(bad_csv)


def test_load_sessions_empty_file(tmp_path: Path):
    empty_csv = tmp_path / "empty.csv"
    empty_csv.write_text("", encoding="utf-8")
    with pytest.raises(DataValidationError):
        load_sessions(empty_csv)


def test_subject_and_format_summaries():
    cleaned, _ = clean_sessions(_sample_raw_df())
    enriched = add_efficiency_column(cleaned)

    subj = build_subject_summary(enriched)
    fmt = build_format_summary(enriched)

    physics = subj[subj["subject"] == "Физика"].iloc[0]
    assert physics["total_hours"] == 5.0
    assert physics["avg_score"] == 67.5
    assert "avg_efficiency" in subj.columns
    assert not fmt.empty


def test_detect_duration_outliers_iqr():
    df = pd.DataFrame(
        {
            "session_id": [1, 2, 3, 4, 5, 6],
            "date": pd.to_datetime(["2026-11-01"] * 6),
            "subject": ["Физика"] * 6,
            "hours": [2.0, 2.5, 2.0, 2.5, 3.0, 10.0],
            "score": [70, 72, 74, 76, 78, 80],
            "format": ["задачи"] * 6,
        }
    )
    outliers = detect_duration_outliers(df)
    assert len(outliers) == 1
    assert outliers.iloc[0]["hours"] == 10.0


def test_full_pipeline_creates_outputs(tmp_path: Path):
    code = run_pipeline("data/study_sessions.csv", str(tmp_path))
    assert code == 0
    assert (tmp_path / "cleaned_sessions.csv").exists()
    assert (tmp_path / "subject_summary.csv").exists()
    assert (tmp_path / "subject_summary.png").exists()
    assert (tmp_path / "score_distribution.png").exists()
    assert (tmp_path / "hours_vs_score.html").exists()


def test_pipeline_returns_error_on_bad_structure(tmp_path: Path):
    code = run_pipeline("data/bad_structure.csv", str(tmp_path))
    assert code == 1
