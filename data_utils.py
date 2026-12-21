"""
data_utils.py
Data loading, cleaning, feature engineering and statistical helpers for the
EduPro learner-demographics & enrollment-behavior project.

Everything the notebook, the Streamlit app and the report need is computed here,
so all three always show the same numbers.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

DATA_PATH = Path(__file__).resolve().parent / "data" / "EduPro_Online_Platform.xlsx"

AGE_BINS = [14, 19, 24, 29, 35]
AGE_LABELS = ["15-19", "20-24", "25-29", "30-35"]

# Learners fall into two clearly separated groups (nobody has 5-8 enrollments),
# so any cut-off between 5 and 9 gives the same "Power" group.
SEGMENT_BINS = [0, 1, 4, np.inf]
SEGMENT_LABELS = ["One-time (1)", "Light (2-4)", "Power (5+)"]


def join_and(items) -> str:
    """['a', 'b', 'c'] -> 'a, b and c'"""
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


# --------------------------------------------------------------------------- #
# Loading
# --------------------------------------------------------------------------- #
def load_tables(path: str | Path = DATA_PATH) -> dict[str, pd.DataFrame]:
    """Read the four sheets of the workbook into DataFrames."""
    with pd.ExcelFile(path) as xl:
        return {name: xl.parse(name) for name in ["Users", "Teachers", "Courses", "Transactions"]}


def audit_tables(t: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One-row-per-check data-quality report (used in notebook + app)."""
    U, T, C, X = t["Users"], t["Teachers"], t["Courses"], t["Transactions"]
    price = X.merge(C[["CourseID", "CoursePrice"]], on="CourseID")
    checks = [
        ("Rows: Users / Teachers / Courses / Transactions",
         f"{len(U):,} / {len(T):,} / {len(C):,} / {len(X):,}", "info"),
        ("Missing values (all tables)", int(sum(df.isna().sum().sum() for df in t.values())), "pass"),
        ("Fully duplicated rows (all tables)", int(sum(df.duplicated().sum() for df in t.values())), "pass"),
        ("Duplicate primary keys",
         int(U.UserID.duplicated().sum() + T.TeacherID.duplicated().sum()
             + C.CourseID.duplicated().sum() + X.TransactionID.duplicated().sum()), "pass"),
        ("Transactions with unknown UserID", int((~X.UserID.isin(U.UserID)).sum()), "pass"),
        ("Transactions with unknown CourseID", int((~X.CourseID.isin(C.CourseID)).sum()), "pass"),
        ("Transactions with unknown TeacherID", int((~X.TeacherID.isin(T.TeacherID)).sum()), "pass"),
        ("Same learner enrolled twice in same course", int(X.duplicated(["UserID", "CourseID"]).sum()), "pass"),
        ("Amount differs from course list price", int(((price.Amount - price.CoursePrice).abs() > 0.01).sum()), "pass"),
        ("Free courses with price > 0 / Paid courses with price = 0",
         f"{int(((C.CourseType == 'Free') & (C.CoursePrice > 0)).sum())} / "
         f"{int(((C.CourseType == 'Paid') & (C.CoursePrice == 0)).sum())}", "pass"),
        ("Learner age range", f"{U.Age.min()} - {U.Age.max()}", "info"),
        ("Transaction dates", f"{X.TransactionDate.min():%Y-%m-%d} to {X.TransactionDate.max():%Y-%m-%d}", "info"),
    ]
    return pd.DataFrame(checks, columns=["Check", "Result", "Type"]).drop(columns="Type")


# --------------------------------------------------------------------------- #
# Feature engineering
# --------------------------------------------------------------------------- #
def build_learner_profile(users: pd.DataFrame, master: pd.DataFrame) -> pd.DataFrame:
    """One row per learner with behavioural features and an engagement segment."""
    agg = master.groupby("UserID").agg(
        Enrollments=("TransactionID", "count"),
        TotalSpend=("Amount", "sum"),
        PaidEnrollments=("IsPaid", "sum"),
        Categories=("CourseCategory", "nunique"),
        FirstEnrollment=("TransactionDate", "min"),
        LastEnrollment=("TransactionDate", "max"),
    )
    prof = users.drop(columns=["Email"]).set_index("UserID").join(agg)
    for col in ["Enrollments", "PaidEnrollments", "Categories"]:
        prof[col] = prof[col].fillna(0).astype(int)
    prof["TotalSpend"] = prof["TotalSpend"].fillna(0.0)
    prof["AgeGroup"] = pd.Categorical(pd.cut(prof.Age, AGE_BINS, labels=AGE_LABELS),
                                      categories=AGE_LABELS, ordered=True)
    prof["Segment"] = pd.cut(prof.Enrollments, SEGMENT_BINS, labels=SEGMENT_LABELS)
    prof["EverPaid"] = prof.PaidEnrollments > 0
    return prof.reset_index()


def build_master(t: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Enrollment-level table: one row per transaction with learner, course, teacher."""
    U, T, C, X = t["Users"], t["Teachers"], t["Courses"], t["Transactions"]
    m = (
        X.merge(U.drop(columns=["Email"]), on="UserID", how="left")
        .merge(C, on="CourseID", how="left")
        .merge(T.add_prefix("Teacher_").rename(columns={"Teacher_TeacherID": "TeacherID"}),
               on="TeacherID", how="left")
    )
    m["AgeGroup"] = pd.cut(m.Age, AGE_BINS, labels=AGE_LABELS)
    m["IsPaid"] = m.Amount > 0
    m["Month"] = m.TransactionDate.dt.to_period("M").dt.to_timestamp()
    m["MonthLabel"] = m.Month.dt.strftime("%b")
    m["Weekday"] = m.TransactionDate.dt.day_name()

    # learner-level engagement segment, attached to each enrollment
    per_user = m.groupby("UserID").size()
    seg = pd.cut(per_user, SEGMENT_BINS, labels=SEGMENT_LABELS).rename("Segment")
    m = m.merge(seg, left_on="UserID", right_index=True, how="left")
    m["Segment"] = pd.Categorical(m["Segment"], categories=SEGMENT_LABELS, ordered=True)
    m["AgeGroup"] = pd.Categorical(m["AgeGroup"], categories=AGE_LABELS, ordered=True)
    return m


def load_all(path: str | Path = DATA_PATH):
    """Convenience: returns (tables, master, learner_profile)."""
    t = load_tables(path)
    master = build_master(t)
    profile = build_learner_profile(t["Users"], master)
    return t, master, profile


# --------------------------------------------------------------------------- #
# Aggregations
# --------------------------------------------------------------------------- #
def course_summary(master: pd.DataFrame, courses: pd.DataFrame) -> pd.DataFrame:
    enr = master.groupby("CourseID").agg(Enrollments=("TransactionID", "count"), Revenue=("Amount", "sum"))
    return courses.merge(enr, left_on="CourseID", right_index=True, how="left").fillna({"Enrollments": 0, "Revenue": 0})


def category_summary(master: pd.DataFrame) -> pd.DataFrame:
    g = master.groupby("CourseCategory")
    out = g.agg(Enrollments=("TransactionID", "count"), Revenue=("Amount", "sum"),
                PaidShare=("IsPaid", "mean"), Learners=("UserID", "nunique"))
    out["RevenueShare"] = out.Revenue / out.Revenue.sum() if out.Revenue.sum() else 0
    return out.sort_values("Enrollments", ascending=False)


def segment_summary(profile: pd.DataFrame) -> pd.DataFrame:
    p = profile[profile.Enrollments > 0]
    g = p.groupby("Segment", observed=True)
    out = g.agg(Learners=("UserID", "count"), Enrollments=("Enrollments", "sum"),
                Revenue=("TotalSpend", "sum"), AvgSpend=("TotalSpend", "mean"),
                AvgCategories=("Categories", "mean"), AvgAge=("Age", "mean"),
                EverPaid=("EverPaid", "mean"))
    out["LearnerShare"] = out.Learners / out.Learners.sum()
    out["EnrollmentShare"] = out.Enrollments / out.Enrollments.sum()
    out["RevenueShare"] = out.Revenue / out.Revenue.sum()
    return out


def teacher_summary(master: pd.DataFrame, teachers: pd.DataFrame) -> pd.DataFrame:
    enr = master.groupby("TeacherID").agg(Enrollments=("TransactionID", "count"), Revenue=("Amount", "sum"))
    return teachers.merge(enr, left_on="TeacherID", right_index=True, how="left").fillna(
        {"Enrollments": 0, "Revenue": 0}).sort_values("Enrollments", ascending=False)


def revenue_concentration(profile: pd.DataFrame) -> dict:
    s = profile.TotalSpend.sort_values(ascending=False).reset_index(drop=True)
    total = s.sum()
    n = len(s)
    return {
        "top10_share": s.head(int(round(n * 0.10))).sum() / total if total else 0,
        "top20_share": s.head(int(round(n * 0.20))).sum() / total if total else 0,
    }


# --------------------------------------------------------------------------- #
# Statistics
# --------------------------------------------------------------------------- #
def cramers_v(table: pd.DataFrame) -> float:
    chi2 = stats.chi2_contingency(table)[0]
    n = table.values.sum()
    k = min(table.shape) - 1
    return float(np.sqrt(chi2 / (n * k))) if k > 0 and n > 0 else float("nan")


def chi_square_row(df: pd.DataFrame, a: str, b: str, label: str) -> dict:
    table = pd.crosstab(df[a], df[b])
    chi2, p, dof, _ = stats.chi2_contingency(table)
    return {
        "Relationship": label, "Chi-square": round(chi2, 2), "df": dof,
        "p-value": round(p, 4), "Cramer's V": round(cramers_v(table), 3),
        "Significant at 5%?": "Yes" if p < 0.05 else "No",
    }


def demographic_association_tests(master: pd.DataFrame, profile: pd.DataFrame) -> pd.DataFrame:
    """Chi-square tests: do age group / gender relate to what and how learners enroll?"""
    paid = master[master.IsPaid]
    p = profile[profile.Enrollments > 0]
    rows = [
        chi_square_row(master, "Gender", "CourseCategory", "Gender x Course category"),
        chi_square_row(master, "AgeGroup", "CourseCategory", "Age group x Course category"),
        chi_square_row(master, "Gender", "CourseLevel", "Gender x Course level"),
        chi_square_row(master, "AgeGroup", "CourseLevel", "Age group x Course level"),
        chi_square_row(master, "Gender", "CourseType", "Gender x Free/Paid"),
        chi_square_row(master, "AgeGroup", "CourseType", "Age group x Free/Paid"),
        chi_square_row(paid, "Gender", "PaymentMethod", "Gender x Payment method (paid only)"),
        chi_square_row(p, "Gender", "Segment", "Gender x Engagement segment (learner level)"),
        chi_square_row(p, "AgeGroup", "Segment", "Age group x Engagement segment (learner level)"),
    ]
    return pd.DataFrame(rows)


def course_driver_tests(course_sum: pd.DataFrame) -> pd.DataFrame:
    """Spearman correlation of course attributes with enrollment count (n = courses)."""
    rows = []
    for col, label in [("CourseRating", "Course rating"), ("CoursePrice", "Course price"),
                       ("CourseDuration", "Course duration (hrs)")]:
        rho, p = stats.spearmanr(course_sum[col], course_sum["Enrollments"])
        rows.append({"Course attribute": label, "Spearman rho vs enrollments": round(rho, 3),
                     "p-value": round(p, 4), "Significant at 5%?": "Yes" if p < 0.05 else "No"})
    paid = course_sum[course_sum.CourseType == "Paid"]
    rho, p = stats.spearmanr(paid.CoursePrice, paid.Enrollments)
    rows.append({"Course attribute": "Price (paid courses only)", "Spearman rho vs enrollments": round(rho, 3),
                 "p-value": round(p, 4), "Significant at 5%?": "Yes" if p < 0.05 else "No"})
    return pd.DataFrame(rows)


def key_metrics(master: pd.DataFrame, profile: pd.DataFrame, courses: pd.DataFrame,
                teachers: pd.DataFrame) -> dict:
    """All headline numbers quoted in the report / app, in one place."""
    seg = segment_summary(profile)
    cs = course_summary(master, courses)
    cat = category_summary(master)
    ts = teacher_summary(master, teachers)
    conc = revenue_concentration(profile)
    top2 = ts.head(2)
    top3_rev = cat.sort_values("Revenue", ascending=False).head(3)
    power = seg.loc["Power (5+)"]
    one = seg.loc["One-time (1)"]
    rho_r, p_r = stats.spearmanr(cs.CourseRating, cs.Enrollments)
    rho_p, p_p = stats.spearmanr(cs.CoursePrice, cs.Enrollments)
    return {
        "learners": len(profile), "enrollments": len(master), "revenue": master.Amount.sum(),
        "avg_enr_per_learner": len(master) / len(profile),
        "paid_share": master.IsPaid.mean(), "free_enrollments": int((~master.IsPaid).sum()),
        "ever_paid_share": profile.EverPaid.mean(),
        "female_share": (profile.Gender == "Female").mean(), "median_age": profile.Age.median(),
        "under18_share": (profile.Age < 18).mean(),
        "power_learners": int(power.Learners), "power_learner_share": power.LearnerShare,
        "power_enr_share": power.EnrollmentShare, "power_rev_share": power.RevenueShare,
        "power_avg_spend": power.AvgSpend, "power_avg_cats": power.AvgCategories,
        "one_learners": int(one.Learners), "one_learner_share": one.LearnerShare,
        "one_enr_share": one.EnrollmentShare, "one_avg_spend": one.AvgSpend,
        "top10_rev_share": conc["top10_share"], "top20_rev_share": conc["top20_share"],
        "top2_teacher_share": top2.Enrollments.sum() / len(master),
        "top2_teacher_rev_share": top2.Revenue.sum() / master.Amount.sum(),
        "top3_cat_rev_share": top3_rev.Revenue.sum() / master.Amount.sum(),
        "top3_cats": list(top3_rev.index),
        "rho_rating": rho_r, "p_rating": p_r,
        "rho_price": rho_p, "p_price": p_p,
        "free_course_avg_enr": cs[cs.CourseType == "Free"].Enrollments.mean(),
        "paid_course_avg_enr": cs[cs.CourseType == "Paid"].Enrollments.mean(),
        "cat_enr_min": int(cat.Enrollments.min()), "cat_enr_max": int(cat.Enrollments.max()),
        "zero_rev_cats": list(cat[cat.Revenue < 1].index),
        "top_cat": cat.index[0], "top_cat_enr": int(cat.Enrollments.iloc[0]),
    }
