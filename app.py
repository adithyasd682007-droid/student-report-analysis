"""Streamlit frontend for the Student Performance Analytics dashboard."""

from __future__ import annotations

import json
import html
import os
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv

from utils.report_generation import create_pdf_report, dataframe_csv
from utils.student_analysis import analyze_students
from utils.validation import (
    DatasetValidationError,
    REQUIRED_COLUMNS,
    SUBJECTS,
    TESTS,
    read_csv_bytes,
    validate_dataframe,
)


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

st.set_page_config(
    page_title="Student Performance Analytics",
    page_icon="\U0001F4CA",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data(show_spinner=False)
def load_sample_data() -> pd.DataFrame:
    """Read the checked-in sample; never regenerate or overwrite it here."""
    return pd.read_csv(BASE_DIR / "data" / "student_performance.csv")


def inject_styles() -> None:
    css_path = BASE_DIR / "assets" / "styles.css"
    css = css_path.read_text(encoding="utf-8") if css_path.exists() else ""
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def section_heading(kicker: str, title: str, description: str = "") -> None:
    st.markdown(f'<div class="section-kicker">{kicker}</div>', unsafe_allow_html=True)
    st.title(title)
    if description:
        st.markdown(f'<p class="section-description">{description}</p>', unsafe_allow_html=True)


def metric_grid(items: list[tuple[str, str, str]], columns: int = 4) -> None:
    for start in range(0, len(items), columns):
        row = st.columns(columns, gap="medium")
        for col, (label, value, note) in zip(row, items[start : start + columns]):
            with col:
                st.markdown(
                    f'<div class="metric-card"><div class="metric-label">{label}</div>'
                    f'<div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>',
                    unsafe_allow_html=True,
                )


def styled_chart(fig: go.Figure, height: int = 360) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=14, r=14, t=35, b=12),
        font=dict(family="Inter, system-ui, sans-serif", color="#26384b", size=12),
        paper_bgcolor="rgba(255,255,255,0)",
        plot_bgcolor="rgba(255,255,255,0)",
        hoverlabel=dict(bgcolor="#172b45", font_color="white"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor="#e4e9ef")
    fig.update_yaxes(gridcolor="#edf0f4", zeroline=False)
    return fig


def render_student_table(frame: pd.DataFrame, columns: list[str], *, height: int = 420) -> None:
    available = [column for column in columns if column in frame.columns]
    st.dataframe(frame[available], width="stretch", hide_index=True, height=height)


def add_download(label: str, frame: pd.DataFrame, filename: str, key: str) -> None:
    st.download_button(label, dataframe_csv(frame), filename, "text/csv", key=key, width="stretch")


inject_styles()

# Sidebar navigation and all classification settings are shared by every view.
st.sidebar.markdown('<div class="sidebar-brand">STUDENT<span>INSIGHTS</span></div>', unsafe_allow_html=True)
st.sidebar.caption("ACADEMIC PERFORMANCE PLATFORM")
pages = [
    "Dashboard Overview",
    "Top Performers",
    "Distinction Students",
    "Failed & At-Risk Students",
    "Subject Analysis",
    "Test Performance",
    "Attendance Analysis",
    "Individual Student Report",
    "Reports & Downloads",
]
page = st.sidebar.radio("Navigate", pages, label_visibility="collapsed", format_func=lambda item: {
    "Dashboard Overview": "â—«  Dashboard Overview",
    "Top Performers": "â™›  Top Performers",
    "Distinction Students": "âœ¦  Distinction Students",
    "Failed & At-Risk Students": "âš‘  Failed & At-Risk",
    "Subject Analysis": "â–¤  Subject Analysis",
    "Test Performance": "âŒ  Test Performance",
    "Attendance Analysis": "â—·  Attendance Analysis",
    "Individual Student Report": "â—Ž  Student Report",
    "Reports & Downloads": "â‡©  Reports & Downloads",
}[item])

st.sidebar.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)
st.sidebar.markdown("#### Academic rules")
pass_average = st.sidebar.slider("Overall pass average (%)", 30, 50, 40, 1)
subject_pass_mark = st.sidebar.slider("Individual subject pass mark (%)", 25, 45, 35, 1)
second_min = max(pass_average, 45)
second_max = max(second_min, 54)
second_default = min(max(50, second_min), second_max)
second_class_mark = st.sidebar.slider("Second Class minimum (%)", second_min, second_max, second_default, 1)
first_min = second_class_mark + 1
first_max = max(first_min, 69)
first_default = min(max(60, first_min), first_max)
first_class_mark = st.sidebar.slider("First Class minimum (%)", first_min, first_max, first_default, 1)
distinction_min = first_class_mark + 1
distinction_mark = st.sidebar.slider("Distinction minimum (%)", distinction_min, 100, min(max(75, distinction_min), 100), 1)
at_risk_average = st.sidebar.slider("At-risk average up to (%)", max(40, pass_average), 60, max(50, pass_average), 1)
attendance_limit = st.sidebar.slider("Low attendance below (%)", 50, 90, 75, 1)
st.sidebar.markdown(
    '<div class="sidebar-rule">A student must meet the overall pass average and the individual subject pass mark. '
    'A mark below either requirement results in a fail.</div>',
    unsafe_allow_html=True,
)

# Main header and upload workflow.
st.markdown('<div class="eyebrow">ACADEMIC INTELLIGENCE <span>â€¢</span> STUDENT SUCCESS</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="hero"><div class="hero-copy"><div class="hero-tag">CLASS PERFORMANCE, MADE CLEAR</div>'
    '<h1>Student Performance<br><em>Analytics</em></h1>'
    '<p>Turn class data into clear insights, fair academic classifications, and focused support.</p></div>'
    '<div class="hero-mark"><div class="hero-ring hero-ring-a"></div><div class="hero-ring hero-ring-b"></div>'
    '<div class="hero-mark-core">S<span>+</span></div></div></div>',
    unsafe_allow_html=True,
)
with st.container(border=True):
    upload_col, source_col = st.columns([1.5, 1], vertical_alignment="center")
    with upload_col:
        uploaded = st.file_uploader("Upload class CSV", type=["csv"], help="Upload a CSV with the required student, subject, attendance, and test columns.")
    with source_col:
        if uploaded:
            st.markdown(f'<div class="source-status"><span class="status-dot"></span> Using <b>{html.escape(uploaded.name)}</b></div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="source-status"><span class="status-dot sample-dot"></span> Using included sample dataset</div>', unsafe_allow_html=True)
        with st.expander("Required CSV columns"):
            st.code(", ".join(REQUIRED_COLUMNS), language=None)

try:
    raw_df = read_csv_bytes(uploaded.getvalue()) if uploaded else load_sample_data()
    validation = validate_dataframe(raw_df)
except DatasetValidationError as exc:
    st.error(f"Dataset could not be processed: {exc}")
    st.stop()
except (OSError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
    st.error(f"Unable to load the dataset: {exc}")
    st.stop()

if validation.issues:
    with st.expander(f"Data quality notes Â· {validation.rejected_rows} row(s) excluded", expanded=True):
        for issue in validation.issues:
            st.warning(issue)
else:
    st.success(f"Validated {len(validation.data):,} student records with no excluded rows.")

analysis = analyze_students(
    validation.data,
    pass_average=pass_average,
    subject_pass_mark=subject_pass_mark,
    distinction_mark=distinction_mark,
    first_class_mark=first_class_mark,
    second_class_mark=second_class_mark,
    at_risk_average=at_risk_average,
    attendance_limit=attendance_limit,
)
students: pd.DataFrame = analysis["students"]
metrics: dict = analysis["metrics"]
subjects: pd.DataFrame = analysis["subject_summary"]
test_summary: pd.DataFrame = analysis["test_summary"]


if page == "Dashboard Overview":
    section_heading("01 / OVERVIEW", "Academic overview", "A live snapshot of outcomes, attendance, and the class learning profile.")
    metric_grid(
        [
            ("Total students", f"{metrics['total_students']:,}", "Validated records"),
            ("Class average", f"{metrics['class_average']:.1f}%", "Across five subjects"),
            ("Highest average", f"{metrics['highest_average']:.1f}%", "Top overall result"),
            ("Lowest average", f"{metrics['lowest_average']:.1f}%", "Overall result"),
            ("Passed", f"{metrics['passed_students']:,}", "Meets overall and subject rules"),
            ("Pass rate", f"{metrics['pass_percentage']:.1f}%", "Of validated students"),
            ("Failed", f"{metrics['failed_students']:,}", "Overall or subject fail rule"),
            ("Failure rate", f"{metrics['failure_percentage']:.1f}%", "Of validated students"),
            ("Distinctions", f"{metrics['distinction_students']:,}", "Meets all distinction rules"),
            ("Avg. attendance", f"{metrics['average_attendance']:.1f}%", f"{metrics['students_low_attendance']} below {attendance_limit}%"),
            ("Average variance", f"{metrics['class_average_variance']:.1f}" if metrics["class_average_variance"] is not None else "—", "Sample variance of student averages"),
            ("At-risk students", f"{metrics['at_risk_students']:,}", "Passing students flagged for support"),
        ],
        columns=4,
    )
    st.markdown('<div class="section-spacer"></div>', unsafe_allow_html=True)
    left, right = st.columns([1.2, 1], gap="large")
    with left:
        with st.container(border=True):
            st.subheader("Subject performance")
            fig = px.bar(subjects, x="Subject", y="Average_Marks", color="Average_Marks", color_continuous_scale=["#cbd9e2", "#246b8e", "#172b45"], range_color=(0, 100), text_auto=".1f", labels={"Average_Marks": "Average marks (%)"})
            fig.update_traces(texttemplate="%{y:.1f}%", textposition="outside", marker_line_width=0, hovertemplate="%{x}<br>Class average: %{y:.1f}%<extra></extra>")
            fig.update_layout(coloraxis_showscale=False, yaxis_range=[0, 110])
    st.plotly_chart(styled_chart(fig, 330), width="stretch", config={"displayModeBar": False})
    with right:
        with st.container(border=True):
            st.subheader("Class result distribution")
            result_counts = students["Academic_Classification"].value_counts().reindex(["Distinction", "First Class", "Second Class", "Pass Class", "Fail"], fill_value=0).rename_axis("Classification").reset_index(name="Students")
            fig = px.bar(result_counts, x="Classification", y="Students", color="Classification", color_discrete_map={"Distinction": "#248567", "First Class": "#246b8e", "Second Class": "#658aa1", "Pass Class": "#d38b36", "Fail": "#bf4a4a"}, text="Students")
            fig.update_traces(textposition="outside", hovertemplate="%{x}<br>Students: %{y}<extra></extra>")
            fig.update_layout(showlegend=False)
            st.plotly_chart(styled_chart(fig, 330), width="stretch", config={"displayModeBar": False})
    left, right = st.columns([1, 1], gap="large")
    with left:
        st.subheader("Assessment progression")
        fig = px.line(test_summary, x="Test", y="Average_Marks", markers=True, text="Average_Marks", labels={"Average_Marks": "Class average (%)"})
        fig.update_traces(line_color="#246b8e", line_width=3, marker_size=9, texttemplate="%{y:.1f}%", textposition="top center", hovertemplate="%{x}<br>Average: %{y:.1f}%<extra></extra>")
        fig.update_yaxes(range=[0, 105])
        st.plotly_chart(styled_chart(fig, 300), width="stretch", config={"displayModeBar": False})
    with right:
        hardest = analysis["most_difficult_subject"]
        st.markdown(
            f'<div class="insight-card"><div class="insight-label">CLASS INSIGHT</div>'
            f'<div class="insight-title">{hardest} needs the most support</div>'
            f'<div class="insight-copy">It has the highest subject failure count ({int(subjects.loc[subjects.Subject == hardest, "Fail_Count"].iloc[0])} students). '
            f'{metrics["at_risk_students"]} additional students meet at least one at-risk indicator.</div></div>',
            unsafe_allow_html=True,
        )

elif page == "Top Performers":
    section_heading("02 / RECOGNITION", "Toppers & top performers", "Ranked on the five-subject overall average. Ties share a rank, and tied students at the cutoff stay together.")
    topper_count = st.selectbox("Show top students", [3, 5, 10], index=1, format_func=lambda value: f"Top {value}")
    ranked_toppers = analysis["toppers"]
    cutoff_rank = int(ranked_toppers.iloc[min(topper_count, len(ranked_toppers)) - 1]["Rank"])
    toppers = ranked_toppers[ranked_toppers["Rank"] <= cutoff_rank].copy()
    toppers.insert(0, "Position", toppers["Rank"].map({1: "ðŸ¥‡ 1", 2: "ðŸ¥ˆ 2", 3: "ðŸ¥‰ 3"}).fillna(toppers["Rank"].astype(str)))
    chart_col, table_col = st.columns([1, 1.25], gap="large")
    with chart_col:
        with st.container(border=True):
            st.subheader("Leaderboard")
            fig = px.bar(toppers.sort_values("Overall_Average"), x="Overall_Average", y="Name", orientation="h", color="Overall_Average", color_continuous_scale=["#a9c3d1", "#246b8e", "#172b45"], range_color=(0, 100), custom_data=["Student_ID", "Attendance_Percentage", "Rank"], labels={"Overall_Average": "Overall average (%)"}, text_auto=".1f")
            fig.update_traces(hovertemplate="%{y}<br>ID: %{customdata[0]}<br>Average: %{x:.1f}%<br>Attendance: %{customdata[1]:.1f}%<br>Rank: %{customdata[2]}<extra></extra>", texttemplate="%{x:.1f}%", textposition="outside")
            fig.update_layout(coloraxis_showscale=False, xaxis_range=[0, 110])
            st.plotly_chart(styled_chart(fig, max(300, 54 * len(toppers))), width="stretch", config={"displayModeBar": False})
    with table_col:
        st.subheader("Top student details")
        render_student_table(toppers, ["Position", "Student_ID", "Name", "Overall_Average", "Attendance_Percentage"], height=350)
    st.caption("The full ranked list is available in Reports & Downloads.")

elif page == "Distinction Students":
    section_heading("03 / ACHIEVEMENT", "Distinction students", "Students must meet the distinction average and pass every individual subject.")
    distinction_rate = metrics["distinction_students"] / metrics["total_students"] * 100 if metrics["total_students"] else 0
    metric_grid(
        [("Distinction students", str(metrics["distinction_students"]), f"{distinction_rate:.1f}% of the class"), ("Minimum average", f"{distinction_mark}%", "Configurable sidebar threshold"), ("Subject pass mark", f"{subject_pass_mark}%", "Required in every subject")],
        columns=3,
    )
    st.info(f"Classification: Distinction â‰¥ {distinction_mark}%; First Class â‰¥ {first_class_mark}%; Second Class â‰¥ {second_class_mark}%; Pass Class â‰¥ {pass_average}%. Any subject below {subject_pass_mark}% results in Fail, regardless of average.")
    distinctions = analysis["distinctions"].sort_values(["Overall_Average", "Student_ID"], ascending=[False, True]).copy()
    if distinctions.empty:
        st.success("No students currently meet all distinction requirements.")
    else:
        st.markdown('<div class="success-panel">âœ“ &nbsp; Distinction criteria met</div>', unsafe_allow_html=True)
        render_student_table(distinctions, ["Student_ID", "Name", "Overall_Average", "Attendance_Percentage", *SUBJECTS, "Academic_Classification"], height=450)
        add_download("Download distinction list", distinctions, "distinction_students.csv", "distinction_csv")

elif page == "Failed & At-Risk Students":
    section_heading("04 / STUDENT SUPPORT", "At-risk & failed students", "Failed records meet a fail rule. At-risk records are passing students who may benefit from timely support.")
    fail_col, risk_col = st.columns(2)
    fail_col.metric("Failed students", metrics["failed_students"], f"Below {pass_average}% average or below subject pass mark")
    risk_col.metric("At-risk students", metrics["at_risk_students"], f"Passing students; attendance threshold {attendance_limit}%")
    st.markdown("**Failure criteria**  Â·  Overall average below the pass threshold **or** any subject below the individual subject pass mark.")
    failed = analysis["failed"].copy()
    failed_subject_count = failed["Failed_Subjects"].apply(lambda value: len(value.split(", ")) if value else 0)
    filter_mode = st.selectbox("Filter failed students", ["All failed students", "Failing in one subject", "Failing in multiple subjects", "Low attendance"], key="failed_filter")
    if filter_mode == "Failing in one subject":
        failed = failed[failed_subject_count == 1]
    elif filter_mode == "Failing in multiple subjects":
        failed = failed[failed_subject_count > 1]
    elif filter_mode == "Low attendance":
        failed = failed[failed["Attendance_Percentage"] < attendance_limit]
    failed_columns = ["Student_ID", "Name", *SUBJECTS, "Overall_Average", "Attendance_Percentage", "Failed_Subjects", "Failure_Reason", "Academic_Classification"]
    if failed.empty:
        st.success("No failed students match this filter.")
    else:
        st.error(f"{len(failed)} failed student record(s) match this view.")
        render_student_table(failed, failed_columns, height=400)
    risk_tab, analysis_tab = st.tabs(["At-risk students", "Subject failure analysis"])
    with risk_tab:
        risk = analysis["at_risk"].sort_values(["Overall_Average", "Attendance_Percentage"])
        if risk.empty:
            st.success("No passing students currently meet the at-risk indicators.")
        else:
            render_student_table(risk, ["Student_ID", "Name", "Overall_Average", "Attendance_Percentage", "Failed_Subjects", "At_Risk_Reason", "Academic_Classification"], height=380)
    with analysis_tab:
        chart_col, detail_col = st.columns([1.1, 1])
        with chart_col:
            fig = px.bar(subjects.sort_values("Fail_Count", ascending=True), x="Fail_Count", y="Subject", orientation="h", color="Fail_Count", color_continuous_scale=["#f3c8c4", "#c94743"], text="Fail_Count", labels={"Fail_Count": "Students failing"})
            fig.update_layout(coloraxis_showscale=False)
            st.plotly_chart(styled_chart(fig, 320), width="stretch", config={"displayModeBar": False})
        with detail_col:
            st.markdown(f'<div class="warning-panel"><div class="insight-label">MOST DIFFICULT SUBJECT</div><div class="insight-title">{analysis["most_difficult_subject"]}</div><div class="insight-copy">Highest count of students below the subject pass mark ({subject_pass_mark}%).</div></div>', unsafe_allow_html=True)
        render_student_table(subjects, ["Subject", "Fail_Count", "Fail_Percentage", "Pass_Count", "Pass_Percentage"], height=290)

elif page == "Subject Analysis":
    section_heading("05 / SUBJECTS", "Subject-wise performance", "Compare attainment, passing outcomes, and score distributions across all five subjects.")
    with st.container(border=True):
        st.subheader("Subject scorecard")
        render_student_table(subjects, ["Subject", "Average_Marks", "Highest_Marks", "Lowest_Marks", "Pass_Count", "Fail_Count", "Pass_Percentage", "Fail_Percentage"], height=300)
    chart_a, chart_b = st.columns(2, gap="large")
    with chart_a:
        st.subheader("Average marks by subject")
        fig = px.bar(subjects, x="Subject", y="Average_Marks", color="Average_Marks", color_continuous_scale=["#cbd9e2", "#246b8e", "#172b45"], range_color=(0, 100), text_auto=".1f", labels={"Average_Marks": "Average marks (%)"})
        fig.update_layout(coloraxis_showscale=False, yaxis_range=[0, 105])
        fig.update_traces(texttemplate="%{y:.1f}%", textposition="outside", hovertemplate="%{x}<br>Mean: %{y:.1f}%<extra></extra>")
        st.plotly_chart(styled_chart(fig, 350), width="stretch", config={"displayModeBar": False})
    with chart_b:
        st.subheader("Pass / fail comparison")
        comparison = subjects.melt(id_vars="Subject", value_vars=["Pass_Count", "Fail_Count"], var_name="Result", value_name="Students")
        fig = px.bar(comparison, x="Subject", y="Students", color="Result", barmode="group", color_discrete_map={"Pass_Count": "#248567", "Fail_Count": "#bf4a4a"}, labels={"Result": "Outcome"}, text="Students")
        fig.update_traces(hovertemplate="%{x}<br>%{fullData.name}: %{y}<extra></extra>")
        st.plotly_chart(styled_chart(fig, 350), width="stretch", config={"displayModeBar": False})
    st.subheader("Student score distribution")
    distribution = students.melt(id_vars=["Student_ID"], value_vars=SUBJECTS, var_name="Subject", value_name="Marks")
    fig = px.box(distribution, x="Subject", y="Marks", color="Subject", points="outliers", color_discrete_sequence=["#246b8e", "#4f9c82", "#d38b36", "#7165a4", "#bc6f70"], hover_data=["Student_ID"])
    fig.update_layout(showlegend=False, yaxis_range=[0, 105])
    st.plotly_chart(styled_chart(fig, 390), width="stretch", config={"displayModeBar": False})
    add_download("Download subject analysis", subjects, "subject_performance_report.csv", "subject_csv")

elif page == "Test Performance":
    section_heading("06 / ASSESSMENTS", "Test performance", "Track class progress across four assessments and inspect individual student trajectories.")
    best_test = test_summary.loc[test_summary["Average_Marks"].idxmax(), "Test"]
    lowest_test = test_summary.loc[test_summary["Average_Marks"].idxmin(), "Test"]
    metric_grid([( "Highest-performing test", str(best_test), f"{test_summary['Average_Marks'].max():.1f}% class average"), ("Lowest-performing test", str(lowest_test), f"{test_summary['Average_Marks'].min():.1f}% class average"), ("Consistent improvers", str((students["Test_Trend"] == "Consistently improved").sum()), "Higher score at every test"), ("Declining students", str((students["Test_Trend"] == "Consistently declined").sum()), "Lower score at every test")], columns=4)
    st.subheader("Class average across tests")
    fig = px.line(test_summary, x="Test", y="Average_Marks", markers=True, text="Average_Marks", labels={"Average_Marks": "Average marks (%)"})
    fig.update_traces(line_color="#246b8e", line_width=3, marker_size=9, texttemplate="%{y:.1f}%", textposition="top center", hovertemplate="%{x}<br>Average: %{y:.1f}%<extra></extra>")
    fig.update_yaxes(range=[0, 105])
    st.plotly_chart(styled_chart(fig, 360), width="stretch", config={"displayModeBar": False})
    st.subheader("Class averages and change between tests")
    render_student_table(test_summary, ["Test", "Average_Marks", "Highest_Marks", "Lowest_Marks", "Change_From_Previous"], height=250)
    st.subheader("Individual test trajectory")
    selected_id = st.selectbox(
        "Select a student",
        students["Student_ID"].tolist(),
        format_func=lambda student_id: f"{students.loc[students['Student_ID'] == student_id, 'Name'].iloc[0]} Â· {student_id}",
        key="test_student",
    )
    individual = students.loc[students["Student_ID"] == selected_id].iloc[0]
    test_frame = pd.DataFrame({"Test": [f"Test {index + 1}" for index in range(4)], "Marks": [individual[test] for test in TESTS]})
    fig = px.line(test_frame, x="Test", y="Marks", markers=True, text="Marks", labels={"Marks": "Marks (%)"})
    fig.update_traces(line_color="#4f9c82", line_width=3, marker_size=10, texttemplate="%{y:.1f}", textposition="top center")
    fig.update_yaxes(range=[0, 105])
    st.plotly_chart(styled_chart(fig, 310), width="stretch", config={"displayModeBar": False})
    trend_frame = students[["Student_ID", "Name", "Test_Trend"]].copy()
    st.subheader("Student progression summary")
    render_student_table(trend_frame, list(trend_frame.columns), height=350)

elif page == "Attendance Analysis":
    section_heading("07 / ATTENDANCE", "Attendance analytics", "See attendance patterns and how they relate to academic performance.")
    metric_grid([( "Average attendance", f"{metrics['average_attendance']:.1f}%", "Class-wide average"), ("At or above threshold", str(metrics["students_attendance_ok"]), f"â‰¥ {attendance_limit}% attendance"), ("Below threshold", str(metrics["students_low_attendance"]), f"Below {attendance_limit}% attendance"), ("Attendance range", f"{metrics['lowest_attendance']:.0f}â€“{metrics['highest_attendance']:.0f}%", "Lowest to highest")], columns=4)
    chart_col, relation_col = st.columns([1, 1.2], gap="large")
    with chart_col:
        st.subheader("Attendance distribution")
        fig = px.histogram(students, x="Attendance_Percentage", nbins=12, color_discrete_sequence=["#246b8e"], labels={"Attendance_Percentage": "Attendance (%)"})
        fig.update_traces(marker_line_color="white", marker_line_width=1, hovertemplate="Attendance range: %{x}<br>Students: %{y}<extra></extra>")
        st.plotly_chart(styled_chart(fig, 340), width="stretch", config={"displayModeBar": False})
    with relation_col:
        st.subheader("Attendance & overall average")
        fig = px.scatter(students, x="Attendance_Percentage", y="Overall_Average", color="Academic_Result", color_discrete_map={"Passed": "#248567", "Failed": "#bf4a4a"}, hover_name="Name", hover_data={"Student_ID": True, "Academic_Classification": True}, labels={"Attendance_Percentage": "Attendance (%)", "Overall_Average": "Overall average (%)"})
        fig.update_layout(legend_title_text="Academic result")
        st.plotly_chart(styled_chart(fig, 340), width="stretch", config={"displayModeBar": False})
    corr = metrics["attendance_correlation"]
    if corr is None:
        st.info("Attendance correlation is unavailable because at least one measure has no variation or there is only one student.")
    else:
        st.info(f"Pearson correlation between attendance and overall average: **{corr:.3f}**. Correlation alone does not show cause and effect.")
    st.subheader(f"Attendance warnings Â· below {attendance_limit}%")
    low_attendance = students[students["Attendance_Percentage"] < attendance_limit].sort_values("Attendance_Percentage")
    if low_attendance.empty:
        st.success("Every student meets the attendance threshold.")
    else:
        render_student_table(low_attendance, ["Student_ID", "Name", "Attendance_Percentage", "Overall_Average", "Academic_Result", "Academic_Classification"], height=360)

elif page == "Individual Student Report":
    section_heading("08 / STUDENT PROFILE", "Individual student report", "Select a student to review academic outcomes, attendance, and development areas.")
    selected_id = st.selectbox(
        "Search by student name or ID",
        students["Student_ID"].tolist(),
        format_func=lambda student_id: f"{students.loc[students['Student_ID'] == student_id, 'Name'].iloc[0]} Â· {student_id}",
        key="report_student",
    )
    record = students.loc[students["Student_ID"] == selected_id].iloc[0]
    student_rank = int(record["Class_Rank"])
    safe_student_id = html.escape(str(record["Student_ID"]))
    safe_student_name = html.escape(str(record["Name"]))
    st.markdown(f'<div class="student-banner"><div><div class="student-id">STUDENT PROFILE &#183; {safe_student_id}</div><div class="student-name">{safe_student_name}</div></div><div class="student-rank">CLASS RANK <b>#{student_rank}</b></div></div>', unsafe_allow_html=True)
    result_color = "success-panel" if record["Academic_Result"] == "Passed" else "danger-panel"
    st.markdown(f'<div class="{result_color}">{record["Academic_Classification"]} &nbsp; Â· &nbsp; {record["Academic_Result"]} &nbsp; Â· &nbsp; Overall average {record["Overall_Average"]:.1f}%</div>', unsafe_allow_html=True)
    metric_grid([( "Attendance", f"{record['Attendance_Percentage']:.1f}%", "Class attendance"), ("Overall average", f"{record['Overall_Average']:.1f}%", "Five-subject average"), ("Class rank", f"#{student_rank}", f"of {metrics['total_students']} students"), ("Result", str(record["Academic_Result"]), str(record["Academic_Classification"]))], columns=4)
    profile_left, profile_right = st.columns(2, gap="large")
    with profile_left:
        st.subheader("Subject results")
        subject_frame = pd.DataFrame({"Subject": SUBJECTS, "Marks": [float(record[s]) for s in SUBJECTS]})
        fig = px.bar(subject_frame, x="Subject", y="Marks", color="Marks", color_continuous_scale=["#d9a34f", "#4f9c82", "#246b8e"], range_color=(0, 100), text_auto=".1f", labels={"Marks": "Marks (%)"})
        fig.add_hline(y=subject_pass_mark, line_dash="dash", line_color="#bf4a4a", annotation_text=f"Pass mark {subject_pass_mark}%")
        fig.update_layout(coloraxis_showscale=False, yaxis_range=[0, 105])
        st.plotly_chart(styled_chart(fig, 340), width="stretch", config={"displayModeBar": False})
    with profile_right:
        st.subheader("Test progression")
        test_frame = pd.DataFrame({"Test": [f"Test {index + 1}" for index in range(4)], "Marks": [float(record[test]) for test in TESTS]})
        fig = px.line(test_frame, x="Test", y="Marks", markers=True, text="Marks", labels={"Marks": "Marks (%)"})
        fig.update_traces(line_color="#246b8e", line_width=3, marker_size=9, texttemplate="%{y:.1f}", textposition="top center")
        fig.update_yaxes(range=[0, 105])
        st.plotly_chart(styled_chart(fig, 340), width="stretch", config={"displayModeBar": False})
    marks = record[SUBJECTS]
    weakest = str(marks.idxmin())
    strongest = str(marks.idxmax())
    improvement = [subject for subject in SUBJECTS if subject_pass_mark <= record[subject] < subject_pass_mark + 5]
    st.subheader("Learning notes")
    st.markdown(f'<div class="insight-card"><div class="insight-copy"><b>Strongest subject:</b> {strongest} ({record[strongest]:.1f}%). &nbsp; <b>Focus area:</b> {weakest} ({record[weakest]:.1f}%).</div><div class="insight-copy">' + (f"Subjects close to the passing mark: {', '.join(improvement)}." if improvement else "No subject is within five marks of the subject pass threshold.") + f" Attendance: {'below' if record['Attendance_Percentage'] < attendance_limit else 'meets'} the configured threshold.</div></div>", unsafe_allow_html=True)
    render_student_table(students[students["Student_ID"] == selected_id], ["Student_ID", "Name", "Attendance_Percentage", *SUBJECTS, *TESTS, "Overall_Average", "Academic_Classification", "Academic_Result", "Class_Rank"], height=160)

elif page == "Reports & Downloads":
    section_heading("09 / EXPORTS", "Reports & downloads", "Export complete, calculated views for review and sharing.")
    st.subheader("CSV reports")
    export_col1, export_col2, export_col3 = st.columns(3, gap="medium")
    with export_col1:
        add_download("Complete student report", students, "complete_student_performance.csv", "full_report_csv")
        add_download("Toppers list", analysis["toppers"], "toppers_list.csv", "toppers_csv")
    with export_col2:
        add_download("Distinction students", analysis["distinctions"], "distinction_students.csv", "distinction_report_csv")
        add_download("Failed students report", analysis["failed"], "failed_students_report.csv", "failed_report_csv")
    with export_col3:
        add_download("At-risk students report", analysis["at_risk"], "at_risk_students_report.csv", "at_risk_report_csv")
        add_download("Subject performance report", subjects, "subject_performance_report.csv", "subject_report_csv")

    st.markdown('<div class="section-spacer"></div>', unsafe_allow_html=True)
    st.subheader("PDF academic report")
    st.caption("A print-ready summary with class metrics, subject chart, toppers, distinctions, and support counts.")
    try:
        pdf_bytes = create_pdf_report(analysis)
        st.download_button("Download academic performance PDF", pdf_bytes, "academic_performance_report.pdf", "application/pdf", width="content")
    except (RuntimeError, ImportError) as exc:
        st.warning(str(exc))

    st.markdown('<div class="section-spacer"></div>', unsafe_allow_html=True)
    st.subheader("Performance summary")
    weakest_subject = analysis["most_difficult_subject"]
    test_slope = float(np.polyfit(np.arange(1, len(test_summary) + 1), test_summary["Average_Marks"], 1)[0])
    summary = {
        "class_average": round(metrics["class_average"], 2),
        "average_attendance": round(metrics["average_attendance"], 2),
        "attendance_marks_correlation": metrics["attendance_correlation"],
        "passed_students": metrics["passed_students"],
        "failed_students": metrics["failed_students"],
        "at_risk_students": metrics["at_risk_students"],
        "strongest_subject": str(subjects.loc[subjects["Average_Marks"].idxmax(), "Subject"]),
        "weakest_subject": weakest_subject,
        "test_trend": "improving" if test_slope > 0.2 else "declining" if test_slope < -0.2 else "mostly stable",
        "recommendations": [
            f"Review learning support in {weakest_subject}.",
            "Follow up with students whose attendance is below the selected threshold.",
            "Monitor test results regularly to check whether support is effective.",
        ],
    }
    if st.button("Generate performance summary"):
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            try:
                from openai import OpenAI

                client = OpenAI(api_key=api_key)
                response = client.chat.completions.create(
                    model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                    messages=[
                        {"role": "system", "content": "You are an educational analytics assistant. Use only the supplied aggregate statistics. Do not invent student facts. Give a concise, supportive class performance summary and practical recommendations."},
                        {"role": "user", "content": json.dumps(summary)},
                    ],
                    response_format={"type": "json_object"},
                )
                st.json(json.loads(response.choices[0].message.content))
            except Exception as exc:
                st.warning(f"AI service was unavailable; showing the built-in summary. Details: {exc}")
                st.json(summary)
        else:
            st.info("No API key found. Showing the built-in summary.")
            st.json(summary)

st.markdown('<div class="footer-note">STUDENT PERFORMANCE ANALYTICS <span>Â·</span> Academic decisions should consider context beyond these indicators.</div>', unsafe_allow_html=True)


