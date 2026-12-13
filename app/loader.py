"""Загрузка, валидация и очистка CSV-журнала учебных сессий."""

from pathlib import Path
import pandas as pd

REQUIRED_COLUMNS = {"session_id", "date", "subject", "hours", "score", "format"}


class DataValidationError(ValueError):
    """Ошибка структуры или содержимого входного CSV-файла."""


def load_sessions(csv_path: str | Path) -> pd.DataFrame:
    """Загружает CSV-файл и проверяет наличие обязательных столбцов."""
    path = Path(csv_path)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Файл данных не найден: {path}")

    try:
        df = pd.read_csv(path)
    except pd.errors.EmptyDataError as exc:
        raise DataValidationError(f"Файл пустой: {path}") from exc
    except Exception as exc:
        raise DataValidationError(f"Не удалось прочитать CSV ({path}): {exc}") from exc

    if df.empty:
        raise DataValidationError("Таблица не содержит строк для анализа.")

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        missing_list = ", ".join(sorted(missing))
        raise DataValidationError(f"Отсутствуют обязательные столбцы: {missing_list}")

    return df


def clean_sessions(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Очищает данные: нормализует текст, убирает дубликаты и обрабатывает пропуски.

    Возвращает очищенный DataFrame и статистику очистки.
    """
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        missing_list = ", ".join(sorted(missing))
        raise DataValidationError(f"Отсутствуют обязательные столбцы: {missing_list}")

    cleaned = df.copy()
    initial_rows = len(cleaned)

    # Нормализация текстовых категорий
    cleaned["subject"] = (
        cleaned["subject"].astype(str).str.strip().str.lower().str.capitalize()
    )
    cleaned["format"] = cleaned["format"].astype(str).str.strip().str.lower()

    # Удаление дубликатов по session_id (оставляем последнюю актуальную запись)
    before_dedup = len(cleaned)
    cleaned = cleaned.drop_duplicates(subset=["session_id"], keep="last")
    duplicates_removed = before_dedup - len(cleaned)

    # Приведение дат и числовых полей
    cleaned["date"] = pd.to_datetime(cleaned["date"], errors="coerce")
    cleaned["hours"] = pd.to_numeric(cleaned["hours"], errors="coerce")
    cleaned["score"] = pd.to_numeric(cleaned["score"], errors="coerce")

    # Строки с некорректной датой или часами <= 0 отбрасываем
    valid_mask = (
        cleaned["date"].notna()
        & cleaned["hours"].notna()
        & (cleaned["hours"] > 0)
        & (cleaned["hours"] <= 24)
    )
    invalid_rows_removed = int((~valid_mask).sum())
    cleaned = cleaned[valid_mask].copy()

    if cleaned.empty:
        raise DataValidationError("После очистки не осталось корректных записей.")

    # Заполняем пропуски в баллах медианой по предмету (или общей медианой)
    missing_scores_filled = int(cleaned["score"].isna().sum())
    subject_medians = cleaned.groupby("subject")["score"].transform("median")
    overall_median = cleaned["score"].median()
    cleaned["score"] = cleaned["score"].fillna(subject_medians).fillna(overall_median)
    cleaned["score"] = cleaned["score"].clip(lower=0, upper=100)

    cleaned = cleaned.sort_values("date").reset_index(drop=True)

    stats = {
        "initial_rows": initial_rows,
        "duplicates_removed": duplicates_removed,
        "invalid_rows_removed": invalid_rows_removed,
        "missing_scores_filled": missing_scores_filled,
        "final_rows": len(cleaned),
    }
    return cleaned, stats
