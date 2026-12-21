"""
charts.py
Reusable matplotlib figures for the EduPro project. Each function takes a DataFrame
(built by data_utils) and returns a matplotlib Figure, so the same chart can be shown
in the notebook, the Streamlit app (st.pyplot) and the PDF report.
"""
from __future__ import annotations

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

import data_utils as du

C = {
    "blue": "#2F6B9A", "orange": "#E07A3F", "teal": "#2A9D8F", "purple": "#7B5EA7",
    "grey": "#9AA0A6", "dark": "#2B2D42", "light": "#E8EDF2",
}
GENDER_COLORS = {"Female": C["purple"], "Male": C["teal"]}
TYPE_COLORS = {"Free": C["teal"], "Paid": C["orange"]}
SEG_COLORS = dict(zip(du.SEGMENT_LABELS, ["#A9BCD0", "#4F7CAC", "#1F3A5F"]))
LEVEL_COLORS = {"Beginner": "#A9D6C8", "Intermediate": "#4FA38F", "Advanced": "#1F5F52"}


def apply_style() -> None:
    plt.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 160, "figure.facecolor": "white",
        "axes.facecolor": "white", "axes.edgecolor": "#CCCCCC", "axes.grid": True,
        "grid.color": "#EEEEEE", "grid.linewidth": 0.8, "axes.axisbelow": True,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.labelsize": 10, "axes.labelcolor": C["dark"], "xtick.labelsize": 9,
        "ytick.labelsize": 9, "legend.frameon": False, "legend.fontsize": 9,
        "font.family": "DejaVu Sans",
    })


apply_style()


def _pct(ax, axis="y", decimals=0):
    fmt = mtick.PercentFormatter(1.0, decimals=decimals)
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def _money(ax, axis="x"):
    fmt = mtick.FuncFormatter(lambda v, _: f"${v/1000:,.0f}k" if abs(v) >= 1000 else f"${v:,.0f}")
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def _empty(msg="No data for the current selection"):
    fig, ax = plt.subplots(figsize=(6, 2))
    ax.axis("off"); ax.text(0.5, 0.5, msg, ha="center", va="center", color=C["grey"])
    return fig


# --------------------------------------------------------------------------- #
# Learner demographics
# --------------------------------------------------------------------------- #
def fig_age_gender(profile: pd.DataFrame):
    if profile.empty: return _empty()
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), constrained_layout=True,
                             gridspec_kw={"width_ratios": [1.6, 1]})
    ax = axes[0]
    ages = np.arange(profile.Age.min(), profile.Age.max() + 1)
    width = 0.4
    for i, g in enumerate(["Female", "Male"]):
        counts = profile[profile.Gender == g].Age.value_counts().reindex(ages, fill_value=0)
        ax.bar(ages + (i - 0.5) * width, counts.values, width, label=g, color=GENDER_COLORS[g])
    ax.set_title("Learners by age and gender"); ax.set_xlabel("Age"); ax.set_ylabel("Learners")
    ax.set_xticks(ages[::2]); ax.legend(ncol=2, loc="upper right")

    ax = axes[1]
    ct = pd.crosstab(profile.AgeGroup, profile.Gender).reindex(du.AGE_LABELS, fill_value=0)
    x = np.arange(len(ct))
    for i, g in enumerate(["Female", "Male"]):
        if g in ct:
            bars = ax.bar(x + (i - 0.5) * width, ct[g], width, color=GENDER_COLORS[g], label=g)
            ax.bar_label(bars, fontsize=8, padding=2)
    ax.set_xticks(x, ct.index); ax.set_title("Learners by age group"); ax.set_xlabel("Age group")
    return fig


def fig_demo_vs_segment(profile: pd.DataFrame):
    """Do power learners look different demographically? (They don't.)"""
    p = profile[profile.Enrollments > 0]
    if p.empty: return _empty()
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), constrained_layout=True)
    segs = [s for s in du.SEGMENT_LABELS if s in set(p.Segment.astype(str))]
    data = [p[p.Segment == s].Age for s in segs]
    bp = axes[0].boxplot(data, tick_labels=segs, patch_artist=True, widths=0.55,
                         medianprops={"color": C["orange"], "linewidth": 2})
    for patch, s in zip(bp["boxes"], segs):
        patch.set_facecolor(SEG_COLORS[s]); patch.set_alpha(0.9)
    axes[0].set_title("Age distribution by engagement segment"); axes[0].set_ylabel("Age")

    ct = pd.crosstab(p.Segment, p.Gender, normalize="index").reindex(segs)
    bottom = np.zeros(len(ct))
    for g in ["Female", "Male"]:
        if g in ct:
            axes[1].bar(ct.index.astype(str), ct[g], bottom=bottom, color=GENDER_COLORS[g], label=g)
            for i, v in enumerate(ct[g]):
                axes[1].text(i, bottom[i] + v / 2, f"{v:.0%}", ha="center", va="center", color="white", fontsize=9)
            bottom += ct[g].values
    axes[1].set_title("Gender mix by engagement segment"); _pct(axes[1]); axes[1].legend(ncol=2, loc="lower right")
    return fig


# --------------------------------------------------------------------------- #
# Enrollment behaviour
# --------------------------------------------------------------------------- #
def fig_category_overview(master: pd.DataFrame):
    if master.empty: return _empty()
    cat = du.category_summary(master)
    order = cat.index[::-1]  # biggest at the top of a horizontal bar chart
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), constrained_layout=True, sharey=True)
    axes[0].barh(order, cat.loc[order, "Enrollments"], color=C["blue"])
    axes[0].set_title("Enrollments by category"); axes[0].set_xlabel("Enrollments")
    axes[0].bar_label(axes[0].containers[0], fmt="%d", padding=3, fontsize=8)
    axes[1].barh(order, cat.loc[order, "Revenue"], color=C["orange"])
    axes[1].set_title("Revenue by category"); axes[1].set_xlabel("Revenue"); _money(axes[1])
    axes[1].bar_label(axes[1].containers[0], labels=[f"${v:,.0f}" for v in cat.loc[order, "Revenue"]],
                      padding=3, fontsize=8)
    axes[1].set_xlim(0, max(cat.Revenue.max() * 1.2, 1))
    axes[0].set_xlim(0, cat.Enrollments.max() * 1.15)
    return fig


def fig_demo_heatmap(master: pd.DataFrame, by: str = "AgeGroup"):
    """Share of each demographic group's enrollments that go to each category."""
    if master.empty: return _empty()
    ct = pd.crosstab(master.CourseCategory, master[by], normalize="columns")
    if by == "AgeGroup":
        ct = ct.reindex(columns=[c for c in du.AGE_LABELS if c in ct.columns])
    cat_order = du.category_summary(master).index
    ct = ct.reindex(cat_order)
    fig, ax = plt.subplots(figsize=(7.5 if by == "AgeGroup" else 5.5, 4.8), constrained_layout=True)
    im = ax.imshow(ct.values, cmap="Blues", vmin=0.04, vmax=0.13, aspect="auto")
    ax.set_xticks(range(ct.shape[1]), ct.columns); ax.set_yticks(range(ct.shape[0]), ct.index)
    ax.grid(False)
    for i in range(ct.shape[0]):
        for j in range(ct.shape[1]):
            v = ct.values[i, j]
            ax.text(j, i, f"{v:.1%}", ha="center", va="center", fontsize=8,
                    color="white" if v > 0.095 else C["dark"])
    label = "age group" if by == "AgeGroup" else by.lower()
    ax.set_title(f"Share of each {label}'s enrollments by category\n(an even split would be {1/12:.1%})", fontsize=11)
    ax.spines[:].set_visible(False)
    fig.colorbar(im, ax=ax, format=mtick.PercentFormatter(1.0, decimals=0), shrink=0.8)
    return fig


def fig_paid_share_by_demo(master: pd.DataFrame):
    if master.empty: return _empty()
    overall = master.IsPaid.mean()
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), constrained_layout=True, sharey=True)
    for ax, by, order, colors in [
        (axes[0], "AgeGroup", du.AGE_LABELS, [C["blue"]] * 4),
        (axes[1], "Gender", ["Female", "Male"], [GENDER_COLORS["Female"], GENDER_COLORS["Male"]]),
    ]:
        s = master.groupby(by, observed=True).IsPaid.mean().reindex([o for o in order if o in set(master[by])])
        bars = ax.bar(s.index.astype(str), s.values, color=colors[: len(s)], width=0.6)
        ax.bar_label(bars, labels=[f"{v:.1%}" for v in s.values], padding=3, fontsize=9)
        ax.axhline(overall, color=C["orange"], ls="--", lw=1.5)
        ax.text(len(s) - 0.5, overall + 0.012, f"overall {overall:.1%}", ha="right", color=C["orange"], fontsize=9)
        ax.set_title(f"Paid share of enrollments by {'age group' if by == 'AgeGroup' else 'gender'}")
        _pct(ax); ax.set_ylim(0, 0.6)
    return fig


def fig_level_mix(master: pd.DataFrame):
    if master.empty: return _empty()
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), constrained_layout=True, sharey=True)
    for ax, by, order in [(axes[0], "AgeGroup", du.AGE_LABELS), (axes[1], "Gender", ["Female", "Male"])]:
        ct = pd.crosstab(master[by], master.CourseLevel, normalize="index")
        ct = ct.reindex([o for o in order if o in ct.index])[[l for l in LEVEL_COLORS if l in ct.columns]]
        left = np.zeros(len(ct))
        for lvl in ct.columns:
            ax.barh(ct.index.astype(str), ct[lvl], left=left, color=LEVEL_COLORS[lvl], label=lvl)
            for i, v in enumerate(ct[lvl]):
                ax.text(left[i] + v / 2, i, f"{v:.0%}", ha="center", va="center", fontsize=8,
                        color="white" if lvl != "Beginner" else C["dark"])
            left += ct[lvl].values
        ax.invert_yaxis(); _pct(ax, "x")
        ax.set_title(f"Course level mix by {'age group' if by == 'AgeGroup' else 'gender'}")
    axes[1].legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    return fig


def fig_monthly(master: pd.DataFrame):
    if master.empty: return _empty()
    m = master.groupby("Month").agg(Enrollments=("TransactionID", "count"), Revenue=("Amount", "sum"))
    fig, ax = plt.subplots(figsize=(11, 3.6), constrained_layout=True)
    x = np.arange(len(m))
    ax.bar(x, m.Enrollments, color=C["blue"], alpha=0.85, label="Enrollments")
    ax.set_xticks(x, [d.strftime("%b") for d in m.index]); ax.set_ylabel("Enrollments")
    ax.set_ylim(0, m.Enrollments.max() * 1.25)
    ax2 = ax.twinx(); ax2.grid(False)
    ax2.plot(x, m.Revenue, color=C["orange"], marker="o", lw=2, label="Revenue")
    _money(ax2, "y"); ax2.set_ylim(0, max(m.Revenue.max() * 1.25, 1)); ax2.set_ylabel("Revenue")
    ax2.spines["right"].set_visible(True); ax2.spines["right"].set_color("#CCCCCC")
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, ncol=2, loc="upper left")
    ax.set_title("Monthly enrollments and revenue")
    return fig


def fig_payment_methods(master: pd.DataFrame):
    paid = master[master.IsPaid]
    if paid.empty: return _empty("No paid enrollments in the current selection")
    s = paid.PaymentMethod.value_counts(normalize=True).sort_values()
    fig, ax = plt.subplots(figsize=(5.5, 3), constrained_layout=True)
    bars = ax.barh(s.index, s.values, color=C["blue"])
    ax.bar_label(bars, labels=[f"{v:.1%}" for v in s.values], padding=3, fontsize=9)
    _pct(ax, "x"); ax.set_xlim(0, s.max() * 1.25); ax.set_title("Payment method (paid enrollments)")
    return fig


# --------------------------------------------------------------------------- #
# Engagement segments
# --------------------------------------------------------------------------- #
def fig_enrollments_per_learner(profile: pd.DataFrame):
    p = profile[profile.Enrollments > 0]
    if p.empty: return _empty()
    counts = p.Enrollments.value_counts().sort_index()
    full = counts.reindex(range(1, int(counts.index.max()) + 1), fill_value=0)
    colors = [SEG_COLORS[str(pd.cut([k], du.SEGMENT_BINS, labels=du.SEGMENT_LABELS)[0])] for k in full.index]
    fig, ax = plt.subplots(figsize=(11, 3.8), constrained_layout=True)
    bars = ax.bar(full.index, full.values, color=colors)
    ax.bar_label(bars, labels=[str(v) if v else "" for v in full.values], fontsize=8, padding=2)
    ax.set_xticks(full.index); ax.set_xlabel("Number of enrollments per learner"); ax.set_ylabel("Learners")
    ax.set_title("Learner engagement is bimodal: casual learners vs. a small power-learner group")
    if len(full) >= 8 and (full.loc[5:8] == 0).all():
        ax.annotate("No learner has\n5-8 enrollments", xy=(6.5, 3), xytext=(6.5, full.max() * 0.45),
                    ha="center", fontsize=9, color=C["dark"],
                    arrowprops={"arrowstyle": "->", "color": C["grey"]})
    handles = [plt.Rectangle((0, 0), 1, 1, color=SEG_COLORS[s]) for s in du.SEGMENT_LABELS]
    ax.legend(handles, du.SEGMENT_LABELS, loc="upper right", ncol=3)
    return fig


def fig_segment_shares(profile: pd.DataFrame):
    seg = du.segment_summary(profile)
    if seg.empty: return _empty()
    fig, ax = plt.subplots(figsize=(8, 4), constrained_layout=True)
    metrics = [("LearnerShare", "Share of learners"), ("EnrollmentShare", "Share of enrollments"),
               ("RevenueShare", "Share of revenue")]
    x = np.arange(len(metrics)); bottom = np.zeros(len(metrics))
    for s in seg.index:
        vals = np.array([seg.loc[s, m] for m, _ in metrics])
        ax.bar(x, vals, bottom=bottom, color=SEG_COLORS[s], label=s, width=0.55)
        for i, v in enumerate(vals):
            if v > 0.04:
                ax.text(i, bottom[i] + v / 2, f"{v:.0%}", ha="center", va="center", fontsize=10,
                        color="white" if s != "One-time (1)" else C["dark"], fontweight="bold")
        bottom += vals
    ax.set_xticks(x, [l for _, l in metrics]); _pct(ax); ax.set_ylim(0, 1)
    ax.legend(loc="center left", bbox_to_anchor=(1.0, 0.5))
    if "Power (5+)" in seg.index:
        pw = seg.loc["Power (5+)"]
        ax.set_title(f"{pw.LearnerShare:.0%} of learners drive {pw.EnrollmentShare:.0%} of "
                     f"enrollments and {pw.RevenueShare:.0%} of revenue")
    else:
        ax.set_title("Learner share vs. enrollment and revenue share")
    return fig


def fig_revenue_lorenz(profile: pd.DataFrame):
    s = profile.TotalSpend.sort_values(ascending=False).reset_index(drop=True)
    if s.sum() == 0: return _empty()
    x = (np.arange(1, len(s) + 1)) / len(s); y = s.cumsum() / s.sum()
    conc = du.revenue_concentration(profile)
    fig, ax = plt.subplots(figsize=(6, 4.2), constrained_layout=True)
    ax.plot(np.r_[0, x], np.r_[0, y], color=C["blue"], lw=2.5, label="Cumulative revenue")
    ax.plot([0, 1], [0, 1], color=C["grey"], ls="--", label="Equal spending")
    ax.fill_between(np.r_[0, x], np.r_[0, y], np.r_[0, x], color=C["blue"], alpha=0.12)
    for q, v in [(0.10, conc["top10_share"]), (0.20, conc["top20_share"])]:
        ax.scatter([q], [v], color=C["orange"], zorder=5)
        ax.annotate(f"top {q:.0%} of learners\n= {v:.0%} of revenue", (q, v), xytext=(q + 0.08, v - 0.17),
                    fontsize=9, arrowprops={"arrowstyle": "-", "color": C["grey"]})
    ax.set_xlabel("Share of learners (highest spenders first)"); ax.set_ylabel("Share of revenue")
    _pct(ax); _pct(ax, "x"); ax.legend(loc="lower right"); ax.set_title("Revenue concentration")
    return fig


# --------------------------------------------------------------------------- #
# Courses and teachers
# --------------------------------------------------------------------------- #
def fig_course_drivers(course_sum: pd.DataFrame):
    if course_sum.empty: return _empty()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), constrained_layout=True, sharey=True)
    for t, g in course_sum.groupby("CourseType"):
        axes[0].scatter(g.CourseRating, g.Enrollments, color=TYPE_COLORS[t], label=t, s=45, alpha=0.85)
    if len(course_sum) > 2:
        k, b = np.polyfit(course_sum.CourseRating, course_sum.Enrollments, 1)
        xs = np.linspace(course_sum.CourseRating.min(), course_sum.CourseRating.max(), 20)
        axes[0].plot(xs, k * xs + b, color=C["dark"], lw=1.5, ls="--")
    rho = course_sum[["CourseRating", "Enrollments"]].corr(method="spearman").iloc[0, 1]
    axes[0].set_title(f"Rating vs. enrollments (Spearman rho = {rho:.2f})")
    axes[0].set_xlabel("Course rating"); axes[0].set_ylabel("Enrollments"); axes[0].legend(title="Course type")

    paid = course_sum[course_sum.CourseType == "Paid"]
    axes[1].scatter(paid.CoursePrice, paid.Enrollments, color=C["orange"], s=45, alpha=0.85)
    if len(paid) > 2:
        rho_p = paid[["CoursePrice", "Enrollments"]].corr(method="spearman").iloc[0, 1]
        rho_txt = f"{rho_p:.2f}".replace("-0.00", "0.00")
        axes[1].set_title(f"Price vs. enrollments, paid courses (rho = {rho_txt})")
    else:
        axes[1].set_title("Price vs. enrollments, paid courses")
    axes[1].set_xlabel("Course price"); _money(axes[1])
    return fig


def fig_teacher_concentration(master: pd.DataFrame, teachers: pd.DataFrame, top_n: int = 10):
    if master.empty: return _empty()
    ts = du.teacher_summary(master, teachers)
    ts = ts[ts.Enrollments > 0]
    top = ts.head(top_n).iloc[::-1]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), constrained_layout=True,
                             gridspec_kw={"width_ratios": [1.5, 1]})
    colors = [C["orange"] if i >= len(top) - 2 else C["blue"] for i in range(len(top))]
    labels = [f"{n} ({e})" for n, e in zip(top.TeacherName, top.Expertise)]
    bars = axes[0].barh(labels, top.Enrollments, color=colors)
    axes[0].bar_label(bars, fmt="%d", padding=3, fontsize=8)
    axes[0].set_title(f"Top {len(top)} teachers by enrollments"); axes[0].set_xlabel("Enrollments")
    axes[0].set_xlim(0, top.Enrollments.max() * 1.12)

    two = ts.head(2)
    shares = pd.DataFrame({
        "Enrollments": [two.Enrollments.sum() / ts.Enrollments.sum(), 1 - two.Enrollments.sum() / ts.Enrollments.sum()],
        "Revenue": [two.Revenue.sum() / max(ts.Revenue.sum(), 1e-9), 1 - two.Revenue.sum() / max(ts.Revenue.sum(), 1e-9)],
    }, index=["Top 2 teachers", f"Other {len(ts) - 2} teachers"])
    x = np.arange(2); bottom = np.zeros(2)
    for name, col in zip(shares.index, [C["orange"], C["blue"]]):
        axes[1].bar(x, shares.loc[name], bottom=bottom, color=col, label=name, width=0.5)
        for i, v in enumerate(shares.loc[name]):
            axes[1].text(i, bottom[i] + v / 2, f"{v:.0%}", ha="center", va="center", color="white", fontweight="bold")
        bottom += shares.loc[name].values
    axes[1].set_xticks(x, ["Enrollments", "Revenue"]); _pct(axes[1])
    axes[1].legend(loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=1)
    axes[1].set_title("Concentration on two teachers")
    return fig


def fig_rating_bands(course_sum: pd.DataFrame):
    if course_sum.empty: return _empty()
    cs = course_sum.copy()
    cs["Band"] = pd.cut(cs.CourseRating, [0, 2, 3, 4, 5], labels=["< 2", "2-3", "3-4", "4-5"])
    g = cs.groupby("Band", observed=True).agg(Courses=("Enrollments", "size"), Avg=("Enrollments", "mean"))
    fig, ax = plt.subplots(figsize=(5.5, 3.6), constrained_layout=True)
    bars = ax.bar(g.index.astype(str), g.Avg, color=C["blue"], width=0.6)
    ax.bar_label(bars, labels=[f"{v:.0f}\n(n={n})" for v, n in zip(g.Avg, g.Courses)], padding=3, fontsize=9)
    ax.set_ylim(0, g.Avg.max() * 1.25); ax.set_xlabel("Course rating band"); ax.set_ylabel("Avg. enrollments per course")
    ax.set_title("Higher-rated courses attract a few more learners")
    return fig
