"""CSV schema checks and safe row-level data validation."""

from __future__ import annotations

from dataclasses import dataclass
import pandas as pd


SUBJECTS = ["Math", "Python", "Statistics", "Physics", "English"]
TESTS = ["Test_1_Avg", "Test_2_Avg", "Test_3_Avg", "Test_4_Avg"]
NUMERIC_COLUMNS = ["Attendance_Percentage", *SUBJECTS, *TESTS]
REQUIRED_COLUMNS = ["Student_ID", "Name", *NUMERIC_COLUMNS]


class DatasetValidationError(ValueError):
    """Raised when an uploaded dataset cannot be interpreted safely."""


@dataclass
class ValidationResult:
    data: pd.DataFrame
    issues: list[str]
    rejected_rows: int
    duplicate_ids: int


def validate_dataframe(source: pd.DataFrame) -> ValidationResult:
    """Return cleaned valid rows and a readable summary of excluded data.

    Rows with missing identity fields, duplicate IDs, nonnumeric values, or
    percentages outside 0–100 are excluded. All rows sharing a duplicate ID
    are excluded so the dashboard never silently chooses one student's row.
    """
    if not isinstance(source, pd.DataFrame):
        raise DatasetValidationError("The uploaded file could not be read as a table.")

    missing = [column for column in REQUIRED_COLUMNS if column not in source.columns]
    if missing:
        raise DatasetValidationError("Missing required columns: " + ", ".join(missing))
    if source.empty:
        raise DatasetValidationError("The CSV contains a header but no student rows.")

    data = source[REQUIRED_COLUMNS].copy()
    data["Student_ID"] = data["Student_ID"].astype("string").str.strip()
    data["Name"] = data["Name"].astype("string").str.strip()

    identity_missing = (
        data["Student_ID"].isna()
        | data["Name"].isna()
        | data["Student_ID"].eq("")
        | data["Name"].eq("")
    )
    duplicate_mask = data["Student_ID"].duplicated(keep=False) & ~identity_missing
    duplicate_ids = int(duplicate_mask.sum())

    invalid_numeric = pd.Series(False, index=data.index)
    invalid_counts: dict[str, int] = {}
    for column in NUMERIC_COLUMNS:
        data[column] = pd.to_numeric(data[column], errors="coerce")
        bad = data[column].isna() | ~data[column].between(0, 100, inclusive="both")
        invalid_numeric |= bad
        count = int(bad.sum())
        if count:
            invalid_counts[column] = count

    reject = identity_missing | duplicate_mask | invalid_numeric
    rejected_rows = int(reject.sum())
    valid = data.loc[~reject].copy().reset_index(drop=True)

    issues: list[str] = []
    if identity_missing.any():
        issues.append(f"{int(identity_missing.sum())} row(s) had a blank Student_ID or Name.")
    if duplicate_ids:
        issues.append(
            f"{duplicate_ids} row(s) had duplicate Student_ID values; all duplicate rows were excluded."
        )
    if invalid_counts:
        detail = ", ".join(f"{column}: {count}" for column, count in invalid_counts.items())
        issues.append(
            f"Rows with missing, nonnumeric, or out-of-range (0–100) values were excluded ({detail})."
        )
    if valid.empty:
        raise DatasetValidationError(
            "No valid student rows remain after validation. Check names, IDs, numeric values, and 0–100 ranges."
        )

    return ValidationResult(valid, issues, rejected_rows, duplicate_ids)


def read_csv_bytes(file_bytes: bytes) -> pd.DataFrame:
    """Read UTF-8 CSV bytes, including common BOM-encoded spreadsheet exports."""
    try:
        from io import BytesIO

        return pd.read_csv(BytesIO(file_bytes), encoding="utf-8-sig")
    except (UnicodeDecodeError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise DatasetValidationError(
            "Could not read this CSV. Save it as UTF-8 CSV and check that rows have a consistent number of columns."
        ) from exc

