"""
EduPro - Learner Demographics & Course Enrollment Behavior dashboard (Streamlit).

Run locally:   streamlit run app.py
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import charts as ch          # noqa: E402
import data_utils as du      # noqa: E402

st.set_page_config(page_title="EduPro Learner Analytics", page_icon="🎓", layout="wide")


# --------------------------------------------------------------------------- #
# Data
# --------------------------------------------------------------------------- #
@st.cache_data(show_spinner="Loading EduPro data...")
def get_data():
    return du.load_all()


tables, master_all, profile_all = get_data()
courses, teachers = tables["Courses"], tables["Teachers"]
km = du.key_metrics(master_all, profile_all, courses, teachers)


def show(fig):
    """Render a matplotlib figure in Streamlit and free its memory."""
    st.pyplot(fig)
    plt.close(fig)


# --------------------------------------------------------------------------- #
# Sidebar filters
# --------------------------------------------------------------------------- #
st.sidebar.title("🎓 EduPro filters")
st.sidebar.caption("Filters apply to every KPI and chart (except the Statistics tab, which uses all data).")

genders = st.sidebar.multiselect("Gender", ["Female", "Male"], default=["Female", "Male"])
age_lo, age_hi = st.sidebar.slider("Learner age", 15, 35, (15, 35))
cats_all = sorted(master_all.CourseCategory.unique())
cats = st.sidebar.multiselect("Course category", cats_all, default=cats_all)
types = st.sidebar.multiselect("Course type", ["Free", "Paid"], default=["Free", "Paid"])
levels_all = ["Beginner", "Intermediate", "Advanced"]
levels = st.sidebar.multiselect("Course level", levels_all, default=levels_all)
segs = st.sidebar.multiselect("Learner engagement segment", du.SEGMENT_LABELS, default=du.SEGMENT_LABELS)
months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
m_lo, m_hi = st.sidebar.select_slider("Months (2025)", options=months, value=("Jan", "Dec"))

mask = (
    master_all.Gender.isin(genders)
    & master_all.Age.between(age_lo, age_hi)
    & master_all.CourseCategory.isin(cats)
    & master_all.CourseType.isin(types)
    & master_all.CourseLevel.isin(levels)
    & master_all.Segment.isin(segs)
    & master_all.TransactionDate.dt.month.between(months.index(m_lo) + 1, months.index(m_hi) + 1)
)
f = master_all[mask]
# learner-level views: lifetime behaviour of learners who match the current filters
fp = profile_all[profile_all.UserID.isin(f.UserID.unique())]
fcs = du.course_summary(f, courses) if not f.empty else du.course_summary(master_all.iloc[0:0], courses)

# --------------------------------------------------------------------------- #
# Header + KPIs
# --------------------------------------------------------------------------- #
st.title("Learner Demographics & Course Enrollment Behavior on EduPro")
st.caption("Interactive companion to the analysis notebook. Data: EduPro online platform, calendar year 2025.")

if f.empty:
    st.warning("No enrollments match the current filters. Please widen your selection.")
    st.stop()

k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Learners", f"{f.UserID.nunique():,}")
k2.metric("Enrollments", f"{len(f):,}")
k3.metric("Revenue", f"${f.Amount.sum():,.0f}")
k4.metric("Enrollments / learner", f"{len(f) / f.UserID.nunique():.2f}")
k5.metric("Paid share", f"{f.IsPaid.mean():.1%}")
k6.metric("Revenue / learner", f"${f.Amount.sum() / f.UserID.nunique():,.0f}")
if len(f) < len(master_all):
    st.caption(f"Showing {len(f):,} of {len(master_all):,} enrollments ({len(f) / len(master_all):.0%}).")

tab_over, tab_demo, tab_seg, tab_course, tab_stats, tab_data = st.tabs(
    ["Overview", "Demographics", "Engagement segments", "Courses & teachers", "Statistics", "Data"]
)

# --------------------------------------------------------------------------- #
# Overview
# --------------------------------------------------------------------------- #
with tab_over:
    st.subheader("Key findings (full dataset)")
    st.markdown(
        f"""
1. **Age and gender do not explain enrollment behavior.** Across 9 chi-square tests no relationship is
   significant (all p > 0.26). Learners of every age group and gender pick the same categories, levels
   and free/paid mix.
2. **A small group of power learners drives the business.** {km['power_learners']} learners
   ({km['power_learner_share']:.0%}) generate {km['power_enr_share']:.0%} of enrollments and
   {km['power_rev_share']:.0%} of revenue (about ${km['power_avg_spend']:,.0f} each vs. ${km['one_avg_spend']:,.0f}
   for one-time learners). {km['one_learner_share']:.0%} of learners enroll only once.
3. **Demand is flat across categories, revenue is not.** Every category gets {km['cat_enr_min']}-{km['cat_enr_max']}
   enrollments, but {du.join_and(km['top3_cats'])} produce {km['top3_cat_rev_share']:.0%} of revenue.
4. **Two teachers handle {km['top2_teacher_share']:.0%} of enrollments** and every power-learner enrollment,
   a concentration risk.
5. **Course rating is modestly linked to enrollments** (rho = {km['rho_rating']:.2f}, p = {km['p_rating']:.2f});
   **price is not** (p = {km['p_price']:.2f}).
"""
    )
    show(ch.fig_monthly(f))
    show(ch.fig_category_overview(f))

# --------------------------------------------------------------------------- #
# Demographics
# --------------------------------------------------------------------------- #
with tab_demo:
    st.subheader("Who are the learners?")
    show(ch.fig_age_gender(fp))
    st.subheader("Do demographics change what learners enroll in?")
    c1, c2 = st.columns([3, 2])
    with c1:
        show(ch.fig_demo_heatmap(f, "AgeGroup"))
    with c2:
        show(ch.fig_demo_heatmap(f, "Gender"))
    st.caption("If age or gender mattered, some cells would stand out. They are all close to an even split.")
    show(ch.fig_paid_share_by_demo(f))
    show(ch.fig_level_mix(f))

# --------------------------------------------------------------------------- #
# Segments
# --------------------------------------------------------------------------- #
with tab_seg:
    st.subheader("How engaged are learners?")
    st.caption("Segments are based on each learner's total enrollments across the whole year, so they stay "
               "the same when you change the filters.")
    show(ch.fig_enrollments_per_learner(fp))
    c1, c2 = st.columns([4, 3])
    with c1:
        show(ch.fig_segment_shares(fp))
    with c2:
        show(ch.fig_revenue_lorenz(fp))
    show(ch.fig_demo_vs_segment(fp))
    seg_tbl = du.segment_summary(fp)
    if not seg_tbl.empty:
        st.dataframe(
            seg_tbl.rename(columns={"AvgSpend": "Avg spend ($)", "AvgCategories": "Avg categories",
                                    "AvgAge": "Avg age", "EverPaid": "Ever paid",
                                    "LearnerShare": "Learner share", "EnrollmentShare": "Enrollment share",
                                    "RevenueShare": "Revenue share"}).round(3)
        )

# --------------------------------------------------------------------------- #
# Courses & teachers
# --------------------------------------------------------------------------- #
with tab_course:
    st.subheader("Course factors")
    show(ch.fig_course_drivers(fcs))
    c1, c2 = st.columns(2)
    with c1:
        show(ch.fig_rating_bands(fcs))
    with c2:
        show(ch.fig_payment_methods(f))
    st.subheader("Teacher concentration")
    show(ch.fig_teacher_concentration(f, teachers))
    st.subheader("Course table")
    cols = ["CourseName", "CourseCategory", "CourseType", "CourseLevel", "CoursePrice",
            "CourseRating", "Enrollments", "Revenue"]
    st.dataframe(fcs[cols].sort_values("Revenue", ascending=False).reset_index(drop=True))

# --------------------------------------------------------------------------- #
# Statistics (always on the full data)
# --------------------------------------------------------------------------- #
with tab_stats:
    st.subheader("Chi-square tests: demographics vs. enrollment behavior")
    st.caption("Null hypothesis: the two variables are independent. A p-value below 0.05 would indicate a "
               "relationship; Cramer's V measures its strength (0 = none, 1 = perfect).")
    st.dataframe(du.demographic_association_tests(master_all, profile_all))
    st.subheader("Course attributes vs. enrollments (Spearman correlation, 60 courses)")
    st.dataframe(du.course_driver_tests(du.course_summary(master_all, courses)))
    st.info("Interpretation: none of the demographic relationships is significant, so age and gender are not "
            "useful for targeting here. Course rating is the only course attribute significantly associated "
            "with enrollments, and the effect is modest.")

# --------------------------------------------------------------------------- #
# Data
# --------------------------------------------------------------------------- #
with tab_data:
    st.subheader("Data quality audit")
    st.dataframe(du.audit_tables(tables))
    st.subheader("Filtered enrollments")
    show_cols = ["TransactionID", "TransactionDate", "UserID", "Age", "Gender", "CourseName", "CourseCategory",
                 "CourseType", "CourseLevel", "Amount", "PaymentMethod", "TeacherID", "Segment"]
    st.dataframe(f[show_cols].head(500))
    st.caption("Showing the first 500 rows. The download contains all filtered rows.")
    st.download_button("Download filtered data (CSV)", data=f[show_cols].to_csv(index=False).encode("utf-8"),
                       file_name="edupro_filtered_enrollments.csv", mime="text/csv")
