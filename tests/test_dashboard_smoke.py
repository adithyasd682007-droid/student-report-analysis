import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class DashboardSmokeTests(unittest.TestCase):
    def test_all_navigation_sections_render_without_exceptions(self):
        app_file = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_file), default_timeout=45).run()
        self.assertEqual(len(app.exception), 0, [item.message for item in app.exception])

        for page in [
            "Dashboard Overview",
            "Top Performers",
            "Distinction Students",
            "Failed & At-Risk Students",
            "Subject Analysis",
            "Test Performance",
            "Attendance Analysis",
            "Individual Student Report",
            "Reports & Downloads",
        ]:
            app.radio[0].set_value(page).run()
            self.assertEqual(len(app.exception), 0, f"{page}: {[item.message for item in app.exception]}")

    def test_uploaded_dataset_replaces_the_sample_in_student_report(self):
        app_file = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_file), default_timeout=45).run()
        upload = (
            "uploaded_class.csv",
            b"Student_ID,Name,Attendance_Percentage,Math,Python,Statistics,Physics,English,Test_1_Avg,Test_2_Avg,Test_3_Avg,Test_4_Avg\n"
            b"UP001,Uploaded Learner,88,81,82,83,84,85,70,75,80,85\n",
            "text/csv",
        )
        app.file_uploader[0].set_value(upload).run()
        self.assertEqual(len(app.exception), 0, [item.message for item in app.exception])
        app.radio[0].set_value("Individual Student Report").run()
        self.assertEqual(len(app.exception), 0, [item.message for item in app.exception])
        self.assertTrue(any("Uploaded Learner" in item.value for item in app.markdown))


if __name__ == "__main__":
    unittest.main()
