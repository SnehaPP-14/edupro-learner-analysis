# Learner Demographics and Course Enrollment Behavior Analysis on EduPro

Data science internship project analysing **3,000 learners** and **10,000 course enrollments** on the (fictional) EduPro online learning platform: who the learners are, how they enroll, and what actually drives revenue.

**Live dashboard:** `<paste your Streamlit URL here>`
**Research paper:** [`report/EduPro_Research_Paper.pdf`](report/EduPro_Research_Paper.pdf)
**Analysis notebook:** [`notebooks/EduPro_Learner_Analysis.ipynb`](notebooks/EduPro_Learner_Analysis.ipynb)

## Key findings

| # | Finding | Evidence |
|---|---------|----------|
| 1 | **Age and gender do not explain enrollment behavior.** Category, level, free/paid choice, payment method and engagement are statistically independent of both. | 9 chi-square tests, all p > 0.26, Cramér's V <= 0.03 |
| 2 | **Demand is flat across categories, revenue is not.** Every category gets 806-916 enrollments, but AI, Business and Project Management earn 61% of revenue. Marketing earns $0. | Category analysis |
| 3 | **15% of learners (454 "power learners") generate 61% of enrollments and 62% of revenue**; 54% of learners enroll only once. | Engagement segmentation |
| 4 | Power learners look **demographically identical** to everyone else and pick paid courses at the same rate (35-37%). They earn more through volume. | Kruskal-Wallis p = 0.83 |
| 5 | **Two teachers** appear on 61% of enrollments and on every power-learner enrollment (concentration risk). | Teacher analysis |
| 6 | Course **rating** is modestly linked to enrollments (rho = 0.28, p = 0.03); **price** is not (p = 0.23). | Spearman correlation |

Recommendations (behavior-based lifecycle marketing, pricing tests for high-demand free categories, a broader instructor bench, a quality review of low-rated best-sellers) are in the paper and notebook.

## Project structure

```
edupro-learner-analysis/
├── app.py                         # Streamlit dashboard
├── data_utils.py                  # loading, audit, feature engineering, statistics
├── charts.py                      # all matplotlib figures (shared by app, notebook, report)
├── requirements.txt
├── data/EduPro_Online_Platform.xlsx
├── notebooks/EduPro_Learner_Analysis.ipynb   # full analysis with outputs
└── report/
    ├── EduPro_Research_Paper.pdf / .md
    ├── build_report.py            # regenerates the paper from the data
    └── figures/
```

## Run it locally

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

streamlit run app.py               # opens the dashboard at http://localhost:8501
```

To open the notebook: `pip install jupyter` then `jupyter notebook notebooks/EduPro_Learner_Analysis.ipynb`.
To rebuild the paper: `pip install reportlab pillow` then `python report/build_report.py`.

## Dashboard

Sidebar filters (gender, age, category, course type, level, engagement segment, months) drive every KPI and chart across six tabs: **Overview**, **Demographics**, **Engagement segments**, **Courses & teachers**, **Statistics** and **Data** (quality audit and CSV download).

## Methodology in brief

1. **Audit** keys, duplicates, missing values and price consistency across the 4 tables (all clean).
2. **Join** tables into an enrollment-level view; derive age groups, paid flag, month and learner-level features.
3. **Test** demographics vs. behavior with chi-square tests of independence (effect size: Cramér's V).
4. **Segment** learners by number of enrollments (One-time / Light / Power); engagement is bimodal, with no learner at 5-8 enrollments.
5. **Relate** course attributes to enrollments with Spearman rank correlation; check teacher concentration.

## Limitations

* One year, transactions only (no completion, refund or satisfaction data).
* Associations, not causal effects; course-level results rest on 60 courses (22 paid).
* The data looks synthetic (near-perfectly even splits), so the "no demographic effect" result should be re-validated on production data.

## Data

`EduPro_Online_Platform.xlsx` with four sheets: `Users` (3,000), `Teachers` (60), `Courses` (60) and `Transactions` (10,000).

## Author

Sneha P P - Data Science Intern, Unified Mentor
