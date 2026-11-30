from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
n = 50
attendance = rng.integers(55, 101, n)
base = np.clip(42 + attendance * 0.42 + rng.normal(0, 9, n), 25, 95)

data = {
    "Student_ID": [f"S{i:03d}" for i in range(1, n + 1)],
    "Name": [f"Student {i}" for i in range(1, n + 1)],
    "Attendance_Percentage": attendance,
}
subjects = ["Math", "Python", "Statistics", "Physics", "English"]
for j, subject in enumerate(subjects):
    data[subject] = np.clip(base + rng.normal(0, 8, n) + (j - 2) * 1.2, 0, 100).round(1)
for j in range(4):
    data[f"Test_{j+1}_Avg"] = np.clip(base + (j - 1.5) * 2.0 + rng.normal(0, 5, n), 0, 100).round(1)

out = Path("data")
out.mkdir(exist_ok=True)
pd.DataFrame(data).to_csv(out / "student_performance.csv", index=False)
print("Created data/student_performance.csv with 50 synthetic students.")
