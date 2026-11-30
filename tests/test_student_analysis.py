import unittest

import pandas as pd

from utils.student_analysis import analyze_students
from utils.validation import SUBJECTS, TESTS


def sample_students():
    rows = [
        ("S01", "Top One", [90, 90, 90, 90, 90], 90, [75, 80, 85, 90]),
        ("S02", "Top Two", [90, 90, 90, 90, 90], 95, [80, 78, 79, 82]),
        ("S03", "Subject Fail", [90, 90, 90, 34, 90], 80, [60, 65, 70, 75]),
        ("S04", "Average Fail", [39, 39, 39, 39, 39], 80, [39, 39, 39, 39]),
        ("S05", "Low Attendance", [60, 60, 60, 60, 60], 60, [60, 61, 62, 63]),
        ("S06", "Near Subject Pass", [38, 70, 70, 70, 70], 85, [60, 62, 63, 64]),
        ("S07", "Pass Class", [44, 44, 44, 44, 44], 90, [50, 48, 47, 45]),
    ]
    records = []
    for student_id, name, marks, attendance, tests in rows:
        row = {"Student_ID": student_id, "Name": name, "Attendance_Percentage": attendance}
        row.update(dict(zip(SUBJECTS, marks)))
        row.update(dict(zip(TESTS, tests)))
        records.append(row)
    return pd.DataFrame(records)


class StudentAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.result = analyze_students(sample_students())
        self.students = self.result["students"].set_index("Student_ID")

    def test_overall_average_and_tie_ranking(self):
        self.assertEqual(self.students.loc["S01", "Overall_Average"], 90)
        self.assertEqual(self.students.loc["S01", "Class_Rank"], 1)
        self.assertEqual(self.students.loc["S02", "Class_Rank"], 1)
        self.assertEqual(self.students.loc["S03", "Class_Rank"], 3)

    def test_failure_rules_override_high_overall_average(self):
        self.assertEqual(self.students.loc["S03", "Academic_Result"], "Failed")
        self.assertEqual(self.students.loc["S03", "Academic_Classification"], "Fail")
        self.assertIn("Physics", self.students.loc["S03", "Failed_Subjects"])
        self.assertIn("Below subject pass mark", self.students.loc["S03", "Failure_Reason"])
        self.assertNotIn("S03", self.result["distinctions"]["Student_ID"].tolist())
        self.assertEqual(self.students.loc["S04", "Academic_Result"], "Failed")
        self.assertIn("Overall average below 40%", self.students.loc["S04", "Failure_Reason"])

    def test_at_risk_is_separate_from_failure(self):
        self.assertEqual(self.students.loc["S05", "Academic_Result"], "Passed")
        self.assertTrue(self.students.loc["S05", "At_Risk"])
        self.assertEqual(self.students.loc["S03", "Academic_Result"], "Failed")
        self.assertFalse(self.students.loc["S03", "At_Risk"])
        self.assertIn("S05", self.result["at_risk"]["Student_ID"].tolist())

    def test_classification_and_subject_summary(self):
        self.assertEqual(self.students.loc["S07", "Academic_Classification"], "Pass Class")
        subjects = self.result["subject_summary"].set_index("Subject")
        self.assertGreater(subjects.loc["Physics", "Fail_Count"], subjects.loc["Math", "Fail_Count"])
        self.assertAlmostEqual(subjects.loc["Math", "Pass_Percentage"] + subjects.loc["Math", "Fail_Percentage"], 100)

    def test_test_trend_identifies_consistent_improvement(self):
        self.assertEqual(self.students.loc["S01", "Test_Trend"], "Consistently improved")
        self.assertEqual(self.students.loc["S07", "Test_Trend"], "Consistently declined")
        self.assertEqual(len(self.result["test_summary"]), 4)

    def test_one_student_correlation_is_safe(self):
        result = analyze_students(sample_students().head(1))
        self.assertIsNone(result["metrics"]["attendance_correlation"])

    def test_sidebar_thresholds_change_results_consistently(self):
        result = analyze_students(
            sample_students(),
            pass_average=45,
            subject_pass_mark=40,
            second_class_mark=50,
            first_class_mark=60,
            distinction_mark=75,
            attendance_limit=80,
        )
        students = result["students"].set_index("Student_ID")
        self.assertEqual(students.loc["S07", "Academic_Result"], "Failed")
        self.assertTrue(students.loc["S05", "At_Risk"])
        self.assertEqual(result["metrics"]["class_average_variance"], sample_students()[SUBJECTS].mean(axis=1).var())


if __name__ == "__main__":
    unittest.main()
