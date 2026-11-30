import unittest

import pandas as pd

from utils.report_generation import create_pdf_report, dataframe_csv
from utils.student_analysis import analyze_students
from utils.validation import SUBJECTS, TESTS


class ReportTests(unittest.TestCase):
    def setUp(self):
        row = {"Student_ID": "S01", "Name": "Example Student", "Attendance_Percentage": 85}
        row.update({subject: 80 for subject in SUBJECTS})
        row.update({test: 75 for test in TESTS})
        failed_row = {"Student_ID": "S02", "Name": "Failing Example", "Attendance_Percentage": 72}
        failed_row.update({subject: 30 for subject in SUBJECTS})
        failed_row.update({test: 32 for test in TESTS})
        self.analysis = analyze_students(pd.DataFrame([row, failed_row]))

    def test_csv_export_contains_calculated_columns_and_values(self):
        exported = dataframe_csv(self.analysis["students"])
        self.assertIn(b"Overall_Average", exported)
        self.assertIn(b"Academic_Classification", exported)
        self.assertIn(b"80.0", exported)

    def test_pdf_report_has_pdf_signature(self):
        pdf = create_pdf_report(self.analysis)
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertGreater(len(pdf), 1000)


if __name__ == "__main__":
    unittest.main()
