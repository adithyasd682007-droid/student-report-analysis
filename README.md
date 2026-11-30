# AI-Powered Student Performance Analytics (PS2)

A Python mini-project that analyses **synthetic student marks and attendance**. It calculates descriptive statistics, correlation and a simple linear trend, visualizes results, flags students who may need academic support, and produces a structured summary. An OpenAI API key is optional.

## Features

- Load the included synthetic CSV or upload another CSV.
- Calculate mean, variance and attendance–marks correlation.
- Plot subject-wise average marks.
- Fit a simple linear trend across four test averages.
- Identify students using configurable marks and attendance thresholds.
- Generate a structured summary; use an optional LLM API for a natural-language JSON summary.
- Download analysed data as CSV.

## Requirements

Python 3.10 or newer is recommended.

## Setup (Windows PowerShell)

```powershell
# 1. Open this project folder in VS Code
python -m venv .venv
.venv\Scripts\Activate.ps1

# 2. Install libraries
pip install -r requirements.txt

# 3. Start the application
streamlit run app.py
```

If the sample CSV is missing, create it:

```powershell
python generate_data.py
```

## Optional AI summary setup

1. Copy `.env.example` to a file named `.env`.
2. Add your own API key after `OPENAI_API_KEY=`.
3. Keep `.env` private. It is excluded by `.gitignore`.
4. Restart Streamlit and click **Generate performance summary**.

Without an API key, the app still works and displays a built-in structured summary. API usage may incur charges depending on your account.

## CSV format

Required columns:

- `Student_ID`, `Name`, `Attendance_Percentage`
- `Math`, `Python`, `Statistics`, `Physics`, `English`
- `Test_1_Avg`, `Test_2_Avg`, `Test_3_Avg`, `Test_4_Avg`

Marks and attendance should be numeric percentages from 0 to 100. Use synthetic or otherwise appropriately authorized data; do not upload identifiable student records to an external AI service.

## Mathematical formulation

Let student i have subject marks `m_ij` for subject j and attendance `a_i`.

**Student average**

`A_i = (m_i1 + m_i2 + ... + m_i5) / 5`

**Class mean**

`Mean(A) = sum(A_i) / n`

**Sample variance**

` s^2 = sum((A_i - Mean(A))^2) / (n - 1) `

**Pearson correlation**

`r = covariance(attendance, average marks) / (std(attendance) * std(average marks))`

**Linear trend**

For test number `x = 1, 2, 3, 4` and class test average `y`, fit:

`y = b0 + b1*x`

The slope `b1` describes the direction of the linear trend.

**At-risk rule (configurable heuristic)**

A student is flagged when:

`Average_Marks < marks_threshold OR Attendance_Percentage < attendance_threshold`

This is a simple project rule, not a validated prediction of a student's future performance.

## Software workflow

CSV load → validation and cleaning → statistics → charts and trend → at-risk table → summary (optional LLM) → CSV download.

## Suggested test cases

| ID | Input | Expected result |
|---|---|---|
| TC01 | Open app without upload | Sample dataset and dashboard appear |
| TC02 | Upload valid CSV | Dashboard uses uploaded records |
| TC03 | CSV missing a required column | Clear validation error |
| TC04 | Marks/attendance contain non-numeric values | Invalid rows are excluded from analysis |
| TC05 | Student below marks threshold | Student appears in at-risk table |
| TC06 | No API key | Built-in summary is displayed |
| TC07 | API key/API unavailable | Warning and built-in summary fallback |

## Limitations

- Synthetic data is for demonstration and does not represent real student outcomes.
- Correlation does not establish causation.
- At-risk labels depend on chosen thresholds.
- The fitted trend summarizes four class averages and should not be treated as a long-term forecast.

## Team presentation

**Problem:** Teachers need a quick way to review marks and attendance.

**Solution:** A dashboard that summarizes student performance, shows trends, and highlights students who may benefit from support.

**Future enhancement:** Add subject-specific recommendations, role-based access, and validated models after obtaining appropriate, consented data.
