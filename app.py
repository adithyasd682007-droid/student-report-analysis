import os
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="Student Performance Analytics", page_icon="🎓", layout="wide")
st.markdown("""
<style>
:root { --ink:#142b3b; --muted:#71818b; --blue:#176b87; --mint:#c7efdf; --line:#e4e9e4; }
html, body, [class*="css"] { font-family:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }
.stApp { background:#f5f6f1; color:var(--ink); }
.block-container { max-width:1500px; padding:1.4rem 2.4rem 3.5rem; }
h1,h2,h3 { color:var(--ink) !important; letter-spacing:-.035em; }
h1 { font-size:2rem !important; font-weight:800 !important; }
h2 { font-size:1.28rem !important; font-weight:750 !important; margin:0 0 .85rem !important; }
[data-testid="stCaptionContainer"] { color:var(--muted); }
[data-testid="stMetric"] { background:#fff; border:1px solid var(--line); border-radius:16px; padding:1.15rem 1.25rem; box-shadow:0 8px 24px rgba(21,43,59,.035); min-height:112px; }
[data-testid="stMetricLabel"] { color:var(--muted); font-size:.82rem; font-weight:650; }
[data-testid="stMetricValue"] { color:var(--ink); font-weight:800; letter-spacing:-.04em; }
[data-testid="stSidebar"] { background:#142b3b; border-right:0; }
[data-testid="stSidebar"] * { color:#f4f7f5; }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color:#bbc9ce; }
[data-testid="stSidebar"] [data-testid="stSlider"] [data-testid="stMarkdownContainer"] { color:#fff; }
[data-testid="stFileUploader"] section { border:1px dashed #9bbcb6; background:#fbfdfb; border-radius:14px; }
.stButton>button, .stDownloadButton>button { border:0; border-radius:10px; background:#176b87; color:white; font-weight:700; padding:.65rem 1rem; transition:all .16s ease; }
.stButton>button:hover, .stDownloadButton>button:hover { background:#10576e; color:white; transform:translateY(-1px); }
[data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:13px; overflow:hidden; }
[data-testid="stAlert"] { border-radius:12px; }
div[data-testid="stVerticalBlockBorderWrapper"] { background:#fff; border-color:var(--line); border-radius:17px; box-shadow:0 8px 26px rgba(21,43,59,.035); }
@media (max-width:700px) { .block-container { padding:1rem 1rem 2rem; } }
</style>
<div style="display:flex;align-items:center;gap:10px;margin:0 0 1.2rem;color:#647780;font-size:.78rem;font-weight:700;letter-spacing:.11em;text-transform:uppercase">
<span style="display:inline-grid;place-items:center;width:30px;height:30px;border-radius:9px;background:#176b87;color:#fff;font-size:16px">S</span> STUDENT SUCCESS LAB <span style="color:#b3c0bd">/</span> PERFORMANCE INTELLIGENCE
</div>
""", unsafe_allow_html=True)

st.markdown("""
<div style="position:relative;overflow:hidden;padding:2rem 2.15rem;margin:.2rem 0 1.5rem;border-radius:22px;background:#142b3b;color:#f6f8f3">
<div style="position:absolute;right:7%;top:-94px;width:280px;height:280px;border:1px solid rgba(199,239,223,.18);border-radius:50%"></div>
<div style="position:absolute;right:11%;top:-57px;width:205px;height:205px;border:1px solid rgba(199,239,223,.2);border-radius:50%"></div>
<div style="position:relative;z-index:1;max-width:760px">
<div style="font-size:.73rem;letter-spacing:.16em;text-transform:uppercase;font-weight:700;color:#a8d7c4;margin-bottom:.8rem">PS2 · EDUCATION ANALYTICS</div>
<div style="font-size:clamp(2rem,4vw,3.15rem);line-height:1.05;font-weight:800;letter-spacing:-.055em">See progress.<br><span style="color:#c7efdf">Shape potential.</span></div>
<div style="margin-top:.9rem;color:#c3d0d2;font-size:.98rem;line-height:1.6">A thoughtful snapshot of achievement, attendance, and student support.</div>
</div>
<div style="position:absolute;right:2rem;bottom:1.7rem;color:#9cb0b4;font-size:.72rem;letter-spacing:.12em;text-transform:uppercase">CLASSROOM OVERVIEW&nbsp; ↗</div>
</div>
""", unsafe_allow_html=True)

REQUIRED = [
    "Student_ID", "Name", "Attendance_Percentage",
    "Math", "Python", "Statistics", "Physics", "English",
    "Test_1_Avg", "Test_2_Avg", "Test_3_Avg", "Test_4_Avg"
]
SUBJECTS = ["Math", "Python", "Statistics", "Physics", "English"]
TESTS = ["Test_1_Avg", "Test_2_Avg", "Test_3_Avg", "Test_4_Avg"]

@st.cache_data
def load_default_data():
    path = "data/student_performance.csv"
    if os.path.exists(path):
        return pd.read_csv(path)
    rng = np.random.default_rng(42)
    n = 50
    attendance = rng.integers(55, 101, n)
    base = np.clip(42 + attendance * 0.42 + rng.normal(0, 9, n), 25, 95)
    data = {
        "Student_ID": [f"S{i:03d}" for i in range(1, n + 1)],
        "Name": [f"Student {i}" for i in range(1, n + 1)],
        "Attendance_Percentage": attendance,
    }
    for j, subject in enumerate(SUBJECTS):
        data[subject] = np.clip(base + rng.normal(0, 8, n) + (j - 2) * 1.2, 0, 100).round(1)
    for j, test in enumerate(TESTS):
        data[test] = np.clip(base + (j - 1.5) * 2.0 + rng.normal(0, 5, n), 0, 100).round(1)
    return pd.DataFrame(data)

with st.container(border=True):
    st.markdown("**Start with your class data**  ·  Upload a CSV or continue with the sample dataset")
    uploaded = st.file_uploader("Upload a student CSV file (or use the sample data)", type=["csv"])
df = pd.read_csv(uploaded) if uploaded else load_default_data()

missing = [c for c in REQUIRED if c not in df.columns]
if missing:
    st.error("Your CSV is missing these required columns: " + ", ".join(missing))
    st.info("Use the sample CSV in the project's data folder as a template.")
    st.stop()

for col in ["Attendance_Percentage"] + SUBJECTS + TESTS:
    df[col] = pd.to_numeric(df[col], errors="coerce")
df = df.dropna(subset=["Attendance_Percentage"] + SUBJECTS + TESTS).copy()
if df.empty:
    st.error("No valid student rows found. Check that marks and attendance are numeric.")
    st.stop()

df["Average_Marks"] = df[SUBJECTS].mean(axis=1)
df["Performance_Status"] = np.where(
    (df["Average_Marks"] < 40) | (df["Attendance_Percentage"] < 75),
    "At Risk", "On Track"
)

st.sidebar.header("Analysis settings")
st.sidebar.markdown("Adjust the support thresholds for this class view.")
pass_mark = st.sidebar.slider("At-risk marks threshold", 0, 100, 40)
attendance_limit = st.sidebar.slider("At-risk attendance threshold (%)", 0, 100, 75)
df["Performance_Status"] = np.where(
    (df["Average_Marks"] < pass_mark) | (df["Attendance_Percentage"] < attendance_limit),
    "At Risk", "On Track"
)

st.markdown("<div style='margin:1.6rem 0 .35rem;color:#70817e;font-size:.72rem;font-weight:750;letter-spacing:.14em;text-transform:uppercase'>01 &nbsp;·&nbsp; CLASS PULSE</div>", unsafe_allow_html=True)
st.subheader("The class, at a glance")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Students analysed", len(df))
c2.metric("Class average", f"{df['Average_Marks'].mean():.1f}%")
c3.metric("Average attendance", f"{df['Attendance_Percentage'].mean():.1f}%")
c4.metric("Students at risk", int((df["Performance_Status"] == "At Risk").sum()))

subject_means = df[SUBJECTS].mean()
corr = df["Attendance_Percentage"].corr(df["Average_Marks"])
trend_means = df[TESTS].mean()
x = np.arange(1, len(TESTS) + 1)
y = trend_means.to_numpy(dtype=float)
slope, intercept = np.polyfit(x, y, 1)
predicted = slope * x + intercept

st.markdown("<div style='margin:2.1rem 0 .35rem;color:#70817e;font-size:.72rem;font-weight:750;letter-spacing:.14em;text-transform:uppercase'>02 &nbsp;·&nbsp; LEARNING LANDSCAPE</div>", unsafe_allow_html=True)
chart_col1, chart_col2 = st.columns(2, gap="large")
with chart_col1:
    st.subheader("Subject performance")
    st.caption("Average marks across the class")
    with st.container(border=True):
        
        fig, ax = plt.subplots(figsize=(8, 4.2), facecolor="white")
        ax.set_facecolor("white")
        subject_means.plot(kind="bar", ax=ax, color=["#176b87", "#55a88b", "#e5aa58", "#7971a8", "#d47e75"], width=0.64)
        ax.set_ylabel("Average marks (%)")
        ax.set_ylim(0, 100)
        ax.grid(axis="y", color="#e7ece7", linewidth=0.8)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("#dce4df")
        ax.tick_params(axis="y", colors="#718096", length=0)
        ax.tick_params(axis="x", rotation=20, colors="#52646b")
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

with chart_col2:
    st.subheader("Assessment trajectory")
    st.caption("Class average across four tests")
    with st.container(border=True):
        
        fig2, ax2 = plt.subplots(figsize=(8, 4.2), facecolor="white")
        ax2.set_facecolor("white")
        ax2.plot(x, y, marker="o", markersize=8, linewidth=3, color="#176b87", markerfacecolor="white", markeredgewidth=2.5, label="Actual class average")
        ax2.plot(x, predicted, linestyle="--", linewidth=2, color="#55a88b", label="Linear trend")
        ax2.set_xticks(x, ["Test 1", "Test 2", "Test 3", "Test 4"])
        ax2.set_ylabel("Average marks (%)")
        ax2.set_ylim(0, 100)
        ax2.grid(axis="y", color="#e7ece7", linewidth=0.8)
        ax2.set_axisbelow(True)
        ax2.spines[["top", "right", "left"]].set_visible(False)
        ax2.spines["bottom"].set_color("#dce4df")
        ax2.tick_params(colors="#718096", length=0)
        ax2.legend(frameon=False, loc="upper left", ncol=2)
        st.pyplot(fig2, use_container_width=True)
        plt.close(fig2)

st.markdown("<div style='margin:2rem 0 .35rem;color:#70817e;font-size:.72rem;font-weight:750;letter-spacing:.14em;text-transform:uppercase'>03 &nbsp;·&nbsp; STATISTICAL LENS</div>", unsafe_allow_html=True)
st.subheader("What the numbers suggest")
m1, m2, m3 = st.columns(3)
m1.metric("Mean of student averages", f"{df['Average_Marks'].mean():.2f}")
m2.metric("Variance of student averages", f"{df['Average_Marks'].var():.2f}")
m3.metric("Attendance–marks correlation", f"{corr:.3f}" if pd.notna(corr) else "Not available")

with st.container(border=True):
    st.write("**Interpretation:** Correlation is between -1 and +1. A positive value indicates that higher attendance tends to be associated with higher marks; correlation alone does not prove cause and effect.")
    st.write("The slope indicates the direction of the fitted trend: positive means improving average marks; negative means declining average marks.")

st.markdown("<div style='margin:2.1rem 0 .35rem;color:#70817e;font-size:.72rem;font-weight:750;letter-spacing:.14em;text-transform:uppercase'>04 &nbsp;·&nbsp; STUDENT SUPPORT</div>", unsafe_allow_html=True)
st.subheader("Students who may need support")
risk_df = df[df["Performance_Status"] == "At Risk"][
    ["Student_ID", "Name", "Attendance_Percentage", "Average_Marks", "Performance_Status"]
].sort_values("Average_Marks")
if risk_df.empty:
    st.success("No students meet the selected at-risk rules.")
else:
    with st.container(border=True):
        st.dataframe(risk_df, use_container_width=True)

st.subheader("Full student performance")
st.caption("Explore the complete class dataset and current support status.")
with st.container(border=True):
    st.dataframe(df[["Student_ID", "Name", "Attendance_Percentage"] + SUBJECTS + ["Average_Marks", "Performance_Status"]], use_container_width=True)

def make_summary(data):
    risk_count = int((data["Performance_Status"] == "At Risk").sum())
    weakest = subject_means.idxmin()
    strongest = subject_means.idxmax()
    direction = "improving" if slope > 0.2 else "declining" if slope < -0.2 else "mostly stable"
    return {
        "class_average": round(float(data["Average_Marks"].mean()), 2),
        "average_attendance": round(float(data["Attendance_Percentage"].mean()), 2),
        "attendance_marks_correlation": round(float(corr), 3) if pd.notna(corr) else None,
        "at_risk_students": risk_count,
        "strongest_subject": strongest,
        "weakest_subject": weakest,
        "test_trend": direction,
        "recommendations": [
            f"Review learning support in {weakest}.",
            "Follow up with students whose attendance is below the selected threshold.",
            "Monitor test results regularly to check whether support is effective."
        ]
    }

st.markdown("<div style='margin:2.1rem 0 .35rem;color:#70817e;font-size:.72rem;font-weight:750;letter-spacing:.14em;text-transform:uppercase'>05 &nbsp;·&nbsp; CLASS BRIEF</div>", unsafe_allow_html=True)
st.subheader("Turn the data into a class brief")
if st.button("Generate performance summary"):
    summary = make_summary(df)
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=api_key)
            response = client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                messages=[
                    {"role": "system", "content": "You are an educational analytics assistant. Use only the supplied aggregate statistics. Do not invent student facts. Give a concise, supportive class performance summary and practical recommendations."},
                    {"role": "user", "content": json.dumps(summary)}
                ],
                response_format={"type": "json_object"}
            )
            st.markdown("**AI-generated summary**")
            st.json(json.loads(response.choices[0].message.content))
        except Exception as exc:
            st.warning(f"AI API was not available ({exc}). Showing the built-in summary instead.")
            st.json(summary)
    else:
        st.info("No API key found. Showing the built-in summary. Add OPENAI_API_KEY to .env to enable the optional AI summary.")
        st.json(summary)

csv = df.to_csv(index=False).encode("utf-8")
st.markdown("<div style='margin-top:1.5rem'></div>", unsafe_allow_html=True)
st.download_button("Download analysed data as CSV", csv, "analysed_student_performance.csv", "text/csv")



