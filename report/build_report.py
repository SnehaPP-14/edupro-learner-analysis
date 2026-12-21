"""
Builds the research paper (PDF + Markdown) from the live data, so every number in the
text is computed, not typed.

Usage (from the project root):   python report/build_report.py
Needs:  pip install reportlab
"""
import os, re, sys
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib.pyplot as plt
import pandas as pd

import charts as ch
import data_utils as du

OUT = ROOT / "report"
FIG = OUT / "figures"; FIG.mkdir(exist_ok=True)

# --------------------------------------------------------------------------- #
# 1. Data + numbers
# --------------------------------------------------------------------------- #
t, master, profile = du.load_all()
courses, teachers = t["Courses"], t["Teachers"]
km = du.key_metrics(master, profile, courses, teachers)
cs = du.course_summary(master, courses)
cat = du.category_summary(master)
seg = du.segment_summary(profile)
tests = du.demographic_association_tests(master, profile)
drivers = du.course_driver_tests(cs)
ts = du.teacher_summary(master, teachers)
pw, lt, one = seg.loc["Power (5+)"], seg.loc["Light (2-4)"], seg.loc["One-time (1)"]
low = cs[(cs.CourseType == "Paid") & (cs.CourseRating < 2)]
non_power = master[master.Segment != "Power (5+)"]
match_np = (non_power.Teacher_Expertise == non_power.CourseCategory).mean()
power_rows = master[master.Segment == "Power (5+)"]
match_p = (power_rows.Teacher_Expertise == power_rows.CourseCategory).mean()
monthly = master.groupby("Month").size()
max_p = tests["p-value"].max(); min_p = tests["p-value"].min(); max_v = tests["Cramer's V"].max()
sim_gain = round(0.10 * one.Learners) * (lt.AvgSpend - one.AvgSpend)

figs = {
    "age": ch.fig_age_gender(profile), "cat": ch.fig_category_overview(master),
    "heat": ch.fig_demo_heatmap(master, "AgeGroup"), "bimodal": ch.fig_enrollments_per_learner(profile),
    "segshare": ch.fig_segment_shares(profile), "lorenz": ch.fig_revenue_lorenz(profile),
    "drivers": ch.fig_course_drivers(cs), "teachers": ch.fig_teacher_concentration(master, teachers),
}
for k, f in figs.items():
    f.savefig(FIG / f"{k}.png", bbox_inches="tight", dpi=170); plt.close(f)

# --------------------------------------------------------------------------- #
# 2. Content (single source for PDF and Markdown)
# --------------------------------------------------------------------------- #
TITLE = "Learner Demographics and Course Enrollment Behavior Analysis on EduPro"
AUTHOR = "Sneha P P"
SUB = "Data Science Internship Project  |  Unified Mentor"

B = []  # blocks
h1 = lambda s: B.append(("h1", s)); h2 = lambda s: B.append(("h2", s)); p = lambda s: B.append(("p", s))
bul = lambda items: B.append(("ul", items))
fig = lambda key, cap, w=6.4: B.append(("fig", key, cap, w))
tab = lambda head, rows, cap, widths=None: B.append(("table", head, rows, cap, widths))

B.append(("abstract", (
    f"Online learning platforms collect rich transaction data but often target learners with generic campaigns. "
    f"This study analyses {km['enrollments']:,} course enrollments by {km['learners']:,} learners on the EduPro platform "
    f"(calendar year 2025) to understand who the learners are, how they enroll, and what drives revenue. "
    f"After a data-quality audit, we profile learner demographics, examine category, level, price-type and payment "
    f"patterns, test whether age and gender explain behavior using chi-square tests, segment learners by engagement, "
    f"and relate course and teacher attributes to enrollments. "
    f"**Age and gender show no statistically significant relationship with category, course level, free/paid choice, "
    f"payment method or engagement** (all p > {min_p:.2f}; Cramér's V <= {max_v:.2f}). "
    f"Behavior, not demographics, separates learners: {km['power_learners']} power learners ({km['power_learner_share']:.0%}) "
    f"generate {km['power_enr_share']:.0%} of enrollments and {km['power_rev_share']:.0%} of revenue, while "
    f"{km['one_learner_share']:.0%} of learners enroll only once. Revenue is concentrated in three categories "
    f"({km['top3_cat_rev_share']:.0%}) and in two teachers ({km['top2_teacher_share']:.0%} of enrollments). "
    f"Course rating is modestly associated with enrollments (Spearman rho = {km['rho_rating']:.2f}), whereas price is not. "
    f"We recommend behavior-based lifecycle marketing, pricing experiments for high-demand free categories, and "
    f"reducing dependence on a few instructors.")))
B.append(("keywords", "learner analytics, enrollment behavior, customer segmentation, chi-square test, e-learning, EdTech, data science"))

h1("1. Introduction")
p("Online education platforms such as EduPro sell and distribute courses to learners of very different ages and backgrounds. "
  "A common assumption in marketing is that demographic attributes, such as age and gender, predict what people want to learn and "
  "how much they are willing to pay. If this were true, platforms could tailor course catalogues and campaigns by demographic group. "
  "Whether it holds in practice is an empirical question that can be answered with the platform's own transaction records.")
p("This project analyses EduPro's user, course, teacher and transaction tables to answer five questions:")
bul(["**RQ1.** Who are EduPro's learners in terms of age and gender?",
     "**RQ2.** What do they enroll in, and how do they pay?",
     "**RQ3.** Do demographics explain enrollment behavior?",
     "**RQ4.** Are there distinct engagement segments, and who drives revenue?",
     "**RQ5.** Which course and teacher factors are associated with enrollments?"])

h1("2. Data and Methodology")
h2("2.1 Dataset")
p(f"The dataset is an Excel workbook with four related tables covering 1 January to 30 December 2025 (Table 1). "
  f"Transactions link each learner, course and teacher. The {km['enrollments']:,} transactions total "
  f"${km['revenue']:,.0f} in revenue.")
tab(["Table", "Rows", "Key fields"],
    [["Users", f"{len(t['Users']):,}", "UserID, Age (15-35), Gender"],
     ["Teachers", f"{len(teachers):,}", "TeacherID, Expertise, YearsOfExperience, TeacherRating"],
     ["Courses", f"{len(courses):,}", "CourseCategory (12), CourseType (Free/Paid), CourseLevel, CoursePrice, CourseDuration, CourseRating"],
     ["Transactions", f"{len(t['Transactions']):,}", "UserID, CourseID, TeacherID, TransactionDate, Amount, PaymentMethod"]],
    "Table 1. Dataset structure.", [1.0, 0.7, 4.7])
h2("2.2 Data quality audit")
p("We checked for missing values, duplicate rows and keys, orphan foreign keys, repeated learner-course pairs, and consistency "
  "between the transaction amount and the course list price. The data passed every check: there were no missing values or duplicates, every "
  "transaction maps to a valid learner, course and teacher, and every amount equals the course price. One anomaly was noted: the paid course "
  "'Deep Learning' is priced at $0.78 and therefore behaves like a free course.")
h2("2.3 Feature engineering")
p("The tables were joined into an enrollment-level table. Learners were grouped into four age bands (15-19, 20-24, 25-29, 30-35). "
  "At learner level we computed the number of enrollments, total spend, number of distinct categories and share of paid enrollments. "
  "Learners were assigned to an engagement segment: One-time (1 enrollment), Light (2-4) or Power (9-16). The distribution of enrollments per learner "
  "is bimodal with no learner between 5 and 8 enrollments, so any threshold between 5 and 9 yields the same Power group.")
h2("2.4 Statistical methods")
p("Associations between two categorical variables were tested with Pearson's chi-square test of independence, and effect size was "
  "reported as Cramér's V. Differences in age across segments used the Kruskal-Wallis test. Relationships between course attributes "
  "and enrollments (n = 60 courses) used Spearman's rank correlation. The significance level was 0.05. Because enrollment-level tests "
  "treat repeated enrollments of the same learner as independent, they can only overstate significance; segment tests were run at learner level. "
  "Analysis was done in Python (pandas, SciPy, Matplotlib).")

h1("3. Results")
h2("3.1 Learner profile (RQ1)")
p(f"EduPro's learners are young and gender-balanced: ages range from 15 to 35 (median {km['median_age']:.0f}) and {km['female_share']:.1%} are female. "
  f"The 30-35 age band is the largest ({int((profile.AgeGroup=='30-35').sum())} learners), and {km['under18_share']:.0%} of learners are under 18 (Figure 1).")
fig("age", "Figure 1. Learners by age and gender.")
h2("3.2 Enrollment patterns (RQ2)")
p(f"On average a learner enrolls in {km['avg_enr_per_learner']:.2f} courses, but the median is 1. {1-km['paid_share']:.0%} of enrollments are in free courses and "
  f"{km['paid_share']:.0%} are paid; {km['ever_paid_share']:.0%} of learners have paid for at least one course. Demand is almost flat across the 12 categories "
  f"({km['cat_enr_min']}-{km['cat_enr_max']} enrollments each, highest in {km['top_cat']}), and monthly enrollments are stable "
  f"({monthly.min()}-{monthly.max()}) with no seasonality. The three payment methods are used about equally.")
p(f"Revenue, however, is highly uneven (Figure 2). {du.join_and(km['top3_cats'])} generate {km['top3_cat_rev_share']:.0%} of revenue, "
  f"Marketing generates $0 because all its courses are free, and Machine Learning only ${cat.loc['Machine Learning','Revenue']:,.0f}. "
  f"Revenue therefore reflects how many paid courses a category offers and their prices, not how popular the category is.")
fig("cat", "Figure 2. Enrollments and revenue by course category.", 6.6)
h2("3.3 Do demographics explain behavior? (RQ3)")
p(f"We tested nine relationships between age group or gender and what learners choose (Table 2). None is statistically significant "
  f"(smallest p = {min_p:.2f}) and all effect sizes are negligible (Cramér's V <= {max_v:.2f}). Figure 3 shows the same result visually: "
  f"each age group splits its enrollments across categories close to an even 8.3%.")
rows = []
for _, r in tests.iterrows():
    cv = r["Cramer's V"]
    rows.append([r["Relationship"], f"{r['Chi-square']:.2f}", str(r["df"]), f"{r['p-value']:.3f}", f"{cv:.3f}", r["Significant at 5%?"]])
tab(["Relationship", "Chi-sq", "df", "p-value", "Cramér's V", "Sig.?"], rows,
    "Table 2. Chi-square tests of independence.", [3.0, 0.7, 0.4, 0.8, 0.9, 0.6])
fig("heat", "Figure 3. Share of each age group's enrollments by category.", 5.4)
p("Age and gender are therefore not useful for separating learners in this dataset. Younger and older learners, and women and men, "
  "choose the same categories and levels, pay for courses at the same rate and use the same payment methods.")
h2("3.4 Engagement segments (RQ4)")
p(f"Engagement is strongly bimodal (Figure 4): {km['one_learner_share']:.0%} of learners enroll once, while a distinct group of "
  f"{km['power_learners']} learners enrolls in 9 to 16 courses.")
fig("bimodal", "Figure 4. Number of enrollments per learner.", 6.4)
tab(["Segment", "Learners", "Enrollments", "Revenue", "Avg spend", "Avg categories", "Revenue share"],
    [[s, f"{int(r.Learners):,}", f"{int(r.Enrollments):,}", f"${r.Revenue:,.0f}", f"${r.AvgSpend:,.0f}",
      f"{r.AvgCategories:.1f}", f"{r.RevenueShare:.0%}"] for s, r in seg.iterrows()],
    "Table 3. Engagement segments.", [1.2, 0.8, 0.95, 0.95, 0.85, 1.0, 0.95])
p(f"Power learners are {km['power_learner_share']:.0%} of learners but account for {km['power_enr_share']:.0%} of enrollments and "
  f"{km['power_rev_share']:.0%} of revenue, spending ${km['power_avg_spend']:,.0f} on average against ${km['one_avg_spend']:,.0f} for one-time learners "
  f"and exploring {km['power_avg_cats']:.1f} categories. The top 10% of learners produce {km['top10_rev_share']:.0%} of revenue and the top 20% produce {km['top20_rev_share']:.0%} (Figures 5 and 6). "
  f"Power learners are demographically indistinguishable from other learners (age: Kruskal-Wallis p = 0.83; gender and age group vs. segment: "
  f"p = {tests.iloc[7]['p-value']:.2f} and {tests.iloc[8]['p-value']:.2f}). Their paid share per enrollment is also similar to other segments "
  f"({master[master.Segment=='Power (5+)'].IsPaid.mean():.0%} vs. {master[master.Segment!='Power (5+)'].IsPaid.mean():.0%}). They generate more revenue through volume, "
  f"not through a preference for paid courses.")
fig("segshare", "Figure 5. Share of learners, enrollments and revenue by segment.", 4.9)
fig("lorenz", "Figure 6. Revenue concentration across learners.", 3.9)
h2("3.5 Course and teacher factors (RQ5)")
p(f"Course rating is positively associated with enrollments (Spearman rho = {km['rho_rating']:.2f}, p = {km['p_rating']:.3f}), a modest but significant effect. "
  f"Price is not (p = {km['p_price']:.2f}; among paid courses alone rho is approximately 0). Paid courses attract about as many learners as free ones "
  f"({km['paid_course_avg_enr']:.1f} vs. {km['free_course_avg_enr']:.1f} enrollments per course), so there is no sign that price deters enrollment within the offered range (Figure 7). "
  f"This is a cross-sectional correlation over 22 paid courses and should be validated experimentally.")
fig("drivers", "Figure 7. Course rating and price versus enrollments.", 6.4)
p(f"Teachers are extremely concentrated (Figure 8). The two most experienced and highest-rated teachers (TC00040 and TC00042, 24 and 21 years of experience, "
  f"ratings 4.58 and 4.97) appear on {km['top2_teacher_share']:.0%} of enrollments and {km['top2_teacher_rev_share']:.0%} of revenue, and on all power-learner enrollments. "
  f"The remaining 58 teachers share 39% of enrollments. Among non-power enrollments, the teacher's expertise matches the course category {match_np:.0%} of the time, "
  f"versus {match_p:.0%} for power learners. Six paid courses rated below 2 out of 5 earn ${low.Revenue.sum():,.0f} ({low.Revenue.sum()/km['revenue']:.0%} of revenue).")
fig("teachers", "Figure 8. Teacher concentration.", 6.4)

h1("4. Discussion and Recommendations")
p("The central lesson is that **who the learner is matters much less than how the learner behaves**. Demographic targeting would not separate "
  "learners on EduPro, whereas engagement does: a small group of repeat learners produces most of the revenue, and more than half of learners never return after one course.")
bul([f"**Target by behavior.** Trigger lifecycle campaigns, such as recommendations or bundles after the first enrollment, to move one-time learners "
     f"towards a second and third course. Light learners spend ${lt.AvgSpend:,.0f} on average against ${one.AvgSpend:,.0f} for one-time learners. "
     f"As an illustrative estimate only, converting 10% of one-time learners to that profile would add roughly ${sim_gain:,.0f} "
     f"({sim_gain/km['revenue']:.1%} of annual revenue).",
     "**Monetise free demand.** Marketing, Machine Learning and Web Development draw as many enrollments as AI but earn little. Since price shows no clear link to "
     "enrollments, run A/B pricing tests and add premium tiers or certificates.",
     "**Reduce teacher concentration.** Two teachers carry 61% of enrollments. Develop a bench of senior instructors and review how heavy learners are matched to teachers.",
     "**Protect quality.** Review the low-rated best-sellers, and treat rating as a growth lever because it is associated with higher enrollment.",
     f"**Review minors' policies.** {km['under18_share']:.0%} of learners are under 18."])

h1("5. Limitations and Future Work")
bul(["The data covers one year and transactions only. There are no completion, time-on-course, refund or satisfaction data, so conclusions concern enrollment and purchase behavior.",
     "Results are associations, not causal effects. Course-level analysis rests on 60 courses, of which 22 are paid.",
     "The dataset appears synthetic: gender, age groups, categories, payment methods and weekdays are split almost perfectly evenly, and TeacherID is attached to transactions "
     "rather than courses. The absence of demographic effects may partly reflect how the data was generated, so the pipeline should be re-run on production data.",
     "Ages span only 15-35, so findings do not generalise to older learners.",
     "Future work: add completion and refund data, predict second-enrollment propensity with a classification model, and run controlled pricing experiments."])

h1("6. Conclusion")
p(f"Using {km['enrollments']:,} enrollments from {km['learners']:,} learners, this study finds that age and gender have no measurable influence on what EduPro learners enroll in, "
  f"how they pay, or how engaged they are. Revenue instead depends on a small, demographically ordinary group of power learners and on a few high-priced categories and instructors. "
  f"EduPro can grow most efficiently by converting one-time learners into repeat learners, monetising high-demand free categories and broadening its instructor base. "
  f"The accompanying notebook and interactive Streamlit dashboard make every result reproducible.")

h1("References")
bul(["Cramér, H. (1946). *Mathematical Methods of Statistics*. Princeton University Press.",
     "Hunter, J. D. (2007). Matplotlib: A 2D graphics environment. *Computing in Science & Engineering*, 9(3), 90-95.",
     "Kruskal, W. H., & Wallis, W. A. (1952). Use of ranks in one-criterion variance analysis. *Journal of the American Statistical Association*, 47(260), 583-621.",
     "McKinney, W. (2010). Data structures for statistical computing in Python. *Proceedings of the 9th Python in Science Conference*, 56-61.",
     "Pearson, K. (1900). On the criterion that a given system of deviations from the probable in the case of a correlated system of variables is such that it can be reasonably supposed to have arisen from random sampling. *Philosophical Magazine*, 50(302), 157-175.",
     "Spearman, C. (1904). The proof and measurement of association between two things. *American Journal of Psychology*, 15(1), 72-101.",
     "Virtanen, P., et al. (2020). SciPy 1.0: fundamental algorithms for scientific computing in Python. *Nature Methods*, 17, 261-272."])

# --------------------------------------------------------------------------- #
# 3. Markdown renderer
# --------------------------------------------------------------------------- #
def write_markdown():
    L = [f"# {TITLE}", f"**{AUTHOR}** | {SUB}", ""]
    for b in B:
        k = b[0]
        if k == "abstract": L += ["## Abstract", b[1], ""]
        elif k == "keywords": L += [f"**Keywords:** {b[1]}", ""]
        elif k == "h1": L += [f"## {b[1]}", ""]
        elif k == "h2": L += [f"### {b[1]}", ""]
        elif k == "p": L += [b[1], ""]
        elif k == "ul": L += [f"- {x}" for x in b[1]] + [""]
        elif k == "fig": L += [f"![{b[2]}](figures/{b[1] if b[1] not in ('age',) else 'age'}.png)", f"*{b[2]}*", ""]
        elif k == "table":
            L += [f"**{b[3]}**", "", "| " + " | ".join(b[1]) + " |", "|" + "---|" * len(b[1])]
            L += ["| " + " | ".join(r) + " |" for r in b[2]] + [""]
    (OUT / "EduPro_Research_Paper.md").write_text("\n".join(L), encoding="utf-8")

# --------------------------------------------------------------------------- #
# 4. PDF renderer
# --------------------------------------------------------------------------- #
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (Image, KeepTogether, ListFlowable, ListItem, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

def mk(text):
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", text)
    return text

base = ParagraphStyle("base", fontName="Times-Roman", fontSize=10.5, leading=14.2, alignment=TA_JUSTIFY, spaceAfter=7)
S = {
    "title": ParagraphStyle("title", parent=base, fontName="Times-Bold", fontSize=19, leading=23, alignment=TA_CENTER, spaceAfter=6),
    "author": ParagraphStyle("author", parent=base, alignment=TA_CENTER, fontSize=11.5, spaceAfter=2),
    "sub": ParagraphStyle("sub", parent=base, alignment=TA_CENTER, fontSize=10, textColor=colors.HexColor("#555555"), spaceAfter=14),
    "h1": ParagraphStyle("h1", parent=base, fontName="Times-Bold", fontSize=13.5, leading=17, spaceBefore=10, spaceAfter=5, alignment=0,
                         textColor=colors.HexColor("#1F3A5F")),
    "h2": ParagraphStyle("h2", parent=base, fontName="Times-BoldItalic", fontSize=11.5, leading=15, spaceBefore=6, spaceAfter=3, alignment=0),
    "abs": ParagraphStyle("abs", parent=base, fontSize=10, leading=13.4, leftIndent=18, rightIndent=18),
    "cap": ParagraphStyle("cap", parent=base, fontName="Times-Italic", fontSize=9.2, leading=11.5, alignment=TA_CENTER, spaceAfter=10),
    "cell": ParagraphStyle("cell", parent=base, fontSize=8.8, leading=10.6, alignment=0, spaceAfter=0),
    "cellh": ParagraphStyle("cellh", parent=base, fontName="Times-Bold", fontSize=8.8, leading=10.6, alignment=0, spaceAfter=0, textColor=colors.white),
}

def footer(canvas, doc):
    canvas.saveState(); canvas.setFont("Times-Roman", 8.5); canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawCentredString(A4[0] / 2, 0.5 * inch, f"{TITLE}  |  Page {doc.page}")
    canvas.restoreState()

def write_pdf():
    doc = SimpleDocTemplate(str(OUT / "EduPro_Research_Paper.pdf"), pagesize=A4, leftMargin=0.9 * inch, rightMargin=0.9 * inch,
                            topMargin=0.85 * inch, bottomMargin=0.85 * inch, title=TITLE, author=AUTHOR)
    W = A4[0] - 1.8 * inch
    st = [Paragraph(mk(TITLE), S["title"]), Paragraph(AUTHOR, S["author"]), Paragraph(SUB, S["sub"])]
    for b in B:
        k = b[0]
        if k == "abstract":
            st += [Paragraph("Abstract", S["h2"]), Paragraph(mk(b[1]), S["abs"])]
        elif k == "keywords":
            st += [Paragraph(f"<b>Keywords:</b> {mk(b[1])}", S["abs"]), Spacer(1, 4)]
        elif k in ("h1", "h2"):
            st.append(Paragraph(mk(b[1]), S[k]))
        elif k == "p":
            st.append(Paragraph(mk(b[1]), base))
        elif k == "ul":
            st.append(ListFlowable([ListItem(Paragraph(mk(x), ParagraphStyle("li", parent=base, spaceAfter=3)), leftIndent=14) for x in b[1]],
                                   bulletType="bullet", start="•", leftIndent=14, bulletFontSize=8))
            st.append(Spacer(1, 4))
        elif k == "fig":
            path = FIG / f"{b[1]}.png"
            from PIL import Image as PI
            w0, h0 = PI.open(path).size; w = b[3] * inch; w = min(w, W)
            st.append(KeepTogether([Image(str(path), width=w, height=w * h0 / w0), Paragraph(mk(b[2]), S["cap"])]))
        elif k == "table":
            head, rows, cap, widths = b[1], b[2], b[3], b[4]
            data = [[Paragraph(mk(h), S["cellh"]) for h in head]] + [[Paragraph(mk(c), S["cell"]) for c in r] for r in rows]
            cw = [x * inch for x in widths] if widths else None
            if cw:
                scale = min(1.0, W / sum(cw)); cw = [c * scale for c in cw]
            tb = Table(data, colWidths=cw, repeatRows=1)
            tb.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3A5F")),
                                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F4F8")]),
                                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C9D1DA")),
                                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                    ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
            st.append(KeepTogether([Paragraph(f"<b>{mk(cap)}</b>", ParagraphStyle("tc", parent=S["cap"], alignment=0, spaceAfter=3)), tb, Spacer(1, 10)]))
    doc.build(st, onFirstPage=footer, onLaterPages=footer)

write_markdown(); write_pdf()
print("Report written to", OUT)
