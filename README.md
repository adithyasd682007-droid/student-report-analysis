
# Student Performance Analytics

A Streamlit academic analytics dashboard for class-level results, attendance, assessments, student support, and downloadable reports. All dashboard measures are calculated from the selected CSV; the included dataset is only the default demonstration input.

## Features

- Responsive dashboard with nine navigation views.
- CSV schema validation, duplicate-ID checks, and safe exclusion of rows with missing, nonnumeric, or out-of-range values.
- Academic outcomes using configurable class thresholds and individual subject pass requirements.
- Ranked topper list with competition ranking for ties, distinctions, failures, and separate at-risk support indicators.
- Subject, test, attendance, and student-level analysis using interactive Plotly charts.
- Individual student reports searchable by name or Student_ID.
- CSV exports for complete records, toppers, distinctions, failures, at-risk students, and subject summaries.
- PDF report with class metrics, a subject chart, leaderboards, distinction details, and support summaries.
- Optional AI-written aggregate class summary when `OPENAI_API_KEY` is configured; the dashboard works without it.

## Project structure

```text
app.py
assets/styles.css
utils/
  validation.py
  student_analysis.py
  report_generation.py
data/student_performance.csv
tests/
```

## Run on Windows PowerShell

From this project folder:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

To run the unit suite:

```powershell
python -m unittest discover -s tests -v
```

## CSV format and validation

The CSV must include these columns (additional columns are ignored):

`Student_ID`, `Name`, `Attendance_Percentage`, `Math`, `Python`, `Statistics`, `Physics`, `English`, `Test_1_Avg`, `Test_2_Avg`, `Test_3_Avg`, `Test_4_Avg`.

Attendance, subject marks, and test averages must be numeric percentages from 0 through 100. Rows with a blank ID/name, a duplicate Student_ID, missing or nonnumeric measure, or an out-of-range measure are excluded with a data quality explanation. All rows belonging to a repeated ID are excluded to avoid arbitrarily selecting a record. The dashboard stops with a clear error if required columns are missing or no valid records remain.

## Academic rules

- Overall average is the arithmetic mean of Math, Python, Statistics, Physics, and English.
- A student fails if their overall average is below the selected pass average **or** any subject is below the selected individual subject pass mark.
- Classification is Fail, Distinction, First Class, Second Class, or Pass Class. The class cutoffs are configurable in the sidebar and constrained to remain in a valid order.
- A failed student is never included as a passing classification or distinction.
- Toppers use competition ranking (`1, 1, 3`) for tied averages. Student_ID sorts tied rows consistently.
- At-risk students are passing students with a near-pass overall average, attendance below the selected limit, or at least one subject close to the pass mark. At-risk status is separate from failure.
- Subject failures count students below the individual subject pass mark. Students who fail only on overall average still appear in the overall failed count.

## Optional AI summary

Copy `.env.example` to `.env` and set `OPENAI_API_KEY` to enable the optional aggregate summary. Keep the key private. The built-in summary and all other dashboard features work without an API key.

## Notes

The included data is synthetic. Attendance and marks are descriptive indicators and should be interpreted with appropriate academic context; correlation does not establish cause and effect. Avoid uploading identifiable student data unless you are authorized to process it.
