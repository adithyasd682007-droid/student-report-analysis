"""Student, subject, test, and attendance analytics."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .validation import SUBJECTS, TESTS


def analyze_students(
    clean_data: pd.DataFrame,
    *,
    pass_average: float = 40,
    subject_pass_mark: float = 35,
    distinction_mark: float = 75,
    first_class_mark: float = 60,
    second_class_mark: float = 50,
    at_risk_average: float = 50,
    attendance_limit: float = 75,
    close_mark_margin: float = 5,
) -> dict[str, object]:
    """Calculate all dashboard tables and metrics from validated input rows."""
    if clean_data.empty:
        raise ValueError("At least one valid student is required for analysis.")
    thresholds = [pass_average, second_class_mark, first_class_mark, distinction_mark]
    if thresholds != sorted(thresholds):
        raise ValueError("Classification thresholds must be in ascending order.")

    data = clean_data.copy()
    data["Overall_Average"] = data[SUBJECTS].mean(axis=1)
    # Preserve the original export field for projects that used this column.
    data["Average_Marks"] = data["Overall_Average"]
    data["Failed_Subjects"] = data.apply(
        lambda row: ", ".join(subject for subject in SUBJECTS if row[subject] < subject_pass_mark), axis=1
    )
    individual_failure = data["Failed_Subjects"].ne("")
    data["Academic_Result"] = np.where(
        (data["Overall_Average"] < pass_average) | individual_failure, "Failed", "Passed"
    )
    data["Failure_Reason"] = data.apply(
        lambda row: "; ".join(
            reason
            for condition, reason in [
                (row["Overall_Average"] < pass_average, f"Overall average below {pass_average:.0f}%"),
                (bool(row["Failed_Subjects"]), f"Below subject pass mark in: {row['Failed_Subjects']}"),
            ]
            if condition
        ),
        axis=1,
    )

    def classification(row: pd.Series) -> str:
        if row["Academic_Result"] == "Failed":
            return "Fail"
        average = row["Overall_Average"]
        if average >= distinction_mark:
            return "Distinction"
        if average >= first_class_mark:
            return "First Class"
        if average >= second_class_mark:
            return "Second Class"
        return "Pass Class"

    data["Academic_Classification"] = data.apply(classification, axis=1)
    data["Class_Rank"] = data["Overall_Average"].rank(method="min", ascending=False).astype(int)

    near_subject_pass = data[SUBJECTS].ge(subject_pass_mark).all(axis=1) & data[SUBJECTS].lt(
        subject_pass_mark + close_mark_margin
    ).any(axis=1)
    risk_average = data["Overall_Average"].between(pass_average, at_risk_average, inclusive="both")
    low_attendance = data["Attendance_Percentage"] < attendance_limit
    data["At_Risk"] = (data["Academic_Result"] == "Passed") & (
        risk_average | low_attendance | near_subject_pass
    )
    data["At_Risk_Reason"] = data.apply(
        lambda row: "; ".join(
            reason
            for condition, reason in [
                (row["Overall_Average"] <= at_risk_average, f"Overall average ≤ {at_risk_average:.0f}%"),
                (row["Attendance_Percentage"] < attendance_limit, f"Attendance below {attendance_limit:.0f}%"),
                (any(subject_pass_mark <= row[s] < subject_pass_mark + close_mark_margin for s in SUBJECTS), "Marks close to subject pass mark"),
            ]
            if condition
        ),
        axis=1,
    )
    data["Performance_Status"] = np.select(
        [data["Academic_Result"] == "Failed", data["At_Risk"]],
        ["Failed", "At Risk"],
        default="On Track",
    )

    toppers = data.sort_values(
        ["Overall_Average", "Student_ID"], ascending=[False, True], kind="stable"
    ).copy()
    toppers.insert(0, "Rank", toppers["Overall_Average"].rank(method="min", ascending=False).astype(int))
    failed = data.loc[data["Academic_Result"] == "Failed"].copy()
    at_risk = data.loc[data["At_Risk"]].copy()
    distinctions = data.loc[data["Academic_Classification"] == "Distinction"].copy()

    total = len(data)
    pass_count = int((data["Academic_Result"] == "Passed").sum())
    fail_count = total - pass_count
    metrics = {
        "total_students": total,
        "class_average": float(data["Overall_Average"].mean()),
        "class_average_variance": float(data["Overall_Average"].var(ddof=1)) if total > 1 else None,
        "highest_average": float(data["Overall_Average"].max()),
        "lowest_average": float(data["Overall_Average"].min()),
        "passed_students": pass_count,
        "failed_students": fail_count,
        "distinction_students": len(distinctions),
        "pass_percentage": pass_count / total * 100 if total else 0.0,
        "failure_percentage": fail_count / total * 100 if total else 0.0,
        "average_attendance": float(data["Attendance_Percentage"].mean()),
        "students_attendance_ok": int((data["Attendance_Percentage"] >= attendance_limit).sum()),
        "students_low_attendance": int(low_attendance.sum()),
        "highest_attendance": float(data["Attendance_Percentage"].max()),
        "lowest_attendance": float(data["Attendance_Percentage"].min()),
        "attendance_correlation": float(data["Attendance_Percentage"].corr(data["Overall_Average"]))
        if total > 1 and data["Attendance_Percentage"].nunique() > 1 and data["Overall_Average"].nunique() > 1
        else None,
        "at_risk_students": len(at_risk),
    }

    subject_rows = []
    for subject in SUBJECTS:
        passes = int(data[subject].ge(subject_pass_mark).sum())
        failures = total - passes
        subject_rows.append(
            {
                "Subject": subject,
                "Average_Marks": float(data[subject].mean()),
                "Highest_Marks": float(data[subject].max()),
                "Lowest_Marks": float(data[subject].min()),
                "Pass_Count": passes,
                "Fail_Count": failures,
                "Pass_Percentage": passes / total * 100 if total else 0.0,
                "Fail_Percentage": failures / total * 100 if total else 0.0,
            }
        )
    subject_summary = pd.DataFrame(subject_rows)
    subject_failures = subject_summary.sort_values("Fail_Count", ascending=False)

    test_rows = []
    previous_average: float | None = None
    for test in TESTS:
        test_average = float(data[test].mean())
        test_rows.append(
            {
                "Test": test.replace("_Avg", "").replace("_", " "),
                "Average_Marks": test_average,
                "Highest_Marks": float(data[test].max()),
                "Lowest_Marks": float(data[test].min()),
                "Change_From_Previous": None if previous_average is None else test_average - previous_average,
            }
        )
        previous_average = test_average
    test_summary = pd.DataFrame(test_rows)
    test_differences = data[TESTS].diff(axis=1)
    data["Test_Trend"] = np.select(
        [test_differences.iloc[:, 1:].gt(0).all(axis=1), test_differences.iloc[:, 1:].lt(0).all(axis=1)],
        ["Consistently improved", "Consistently declined"],
        default="Mixed / stable",
    )

    return {
        "students": data,
        "toppers": toppers,
        "distinctions": distinctions,
        "failed": failed,
        "at_risk": at_risk,
        "subject_summary": subject_summary,
        "subject_failures": subject_failures,
        "test_summary": test_summary,
        "metrics": metrics,
        "most_difficult_subject": str(subject_failures.iloc[0]["Subject"]),
    }

