"""
Healthcare Analytics — Hospital Readmissions
Visualisations from CMS Hospital Readmissions & Deaths data

Author: Akansha Singh
"""

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import mysql.connector
import os

# ── CONFIG ──────────────────────────────────────────────────────────
DB_CONFIG = {
    "host"    : "localhost",
    "user"    : "root",
    "password": "",
    "database": "healthcare_analytics",
}

CHARTS_DIR = "charts"
os.makedirs(CHARTS_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family"      : "sans-serif",
    "font.size"        : 11,
    "axes.spines.top"  : False,
    "axes.spines.right": False,
    "axes.grid"        : True,
    "grid.alpha"       : 0.3,
    "grid.linestyle"   : "--",
    "figure.dpi"       : 130,
})

TEAL  = "#0d7377"
DARK  = "#1a1a2e"
RED   = "#c0392b"
BLUE  = "#2c3e7a"
GOLD  = "#B8860B"
MUTED = "#7f8c8d"
GREEN = "#1a7a4a"

def query(sql):
    conn = mysql.connector.connect(**DB_CONFIG)
    df   = pd.read_sql(sql, conn)
    conn.close()
    return df


# ════════════════════════════════════════════════════════════════════
# CHART 1 — National Average by Condition
# Business question: Which conditions carry the most readmission risk?
# ════════════════════════════════════════════════════════════════════

df1 = query("""
    SELECT
        measure_name,
        ROUND(AVG(score), 2)  AS avg_rate,
        ROUND(MIN(score), 2)  AS best_rate,
        ROUND(MAX(score), 2)  AS worst_rate
    FROM hospital_readmissions
    WHERE score IS NOT NULL
      AND measure_name LIKE '%Readmission%'
       OR measure_name LIKE '%readmission%'
    GROUP BY measure_name
    ORDER BY avg_rate DESC
""")

# Shorten labels
df1["label"] = df1["measure_name"].str.replace(
    "Rate of readmission ", "", regex=False).str.replace(
    "30-Day Readmission Rate", "30-Day", regex=False).str[:45]

fig, ax = plt.subplots(figsize=(12, 7))

colors = [RED if v > 20 else TEAL for v in df1["avg_rate"]]
bars   = ax.barh(df1["label"][::-1], df1["avg_rate"][::-1],
                 color=colors[::-1], edgecolor="white", height=0.65)

# Error bars showing range
for i, (_, row) in enumerate(df1[::-1].iterrows()):
    ax.plot([row["best_rate"], row["worst_rate"]],
            [i, i], color=MUTED, linewidth=2, alpha=0.6)
    ax.scatter([row["best_rate"], row["worst_rate"]],
               [i, i], color=MUTED, s=30, zorder=5)

for bar, val in zip(bars, df1["avg_rate"][::-1]):
    ax.text(bar.get_width() + 0.3,
            bar.get_y() + bar.get_height() / 2,
            f"{val}%", va="center", fontsize=9, color=DARK)

ax.set_xlabel("Readmission Rate (%)")
ax.set_title("Hospital Readmission Rates by Condition — National Average\nBars show average · Lines show best-to-worst range",
             fontsize=13, fontweight="bold", pad=15)
ax.set_xlim(0, 38)

from matplotlib.patches import Patch
ax.legend(handles=[
    Patch(facecolor=RED,  label="Above 20% — high risk"),
    Patch(facecolor=TEAL, label="Below 20%"),
], loc="lower right")

plt.tight_layout()
plt.savefig(f"{CHARTS_DIR}/01_conditions_overview.png", bbox_inches="tight")
plt.close()
print("Chart 1 saved.")


# ════════════════════════════════════════════════════════════════════
# CHART 2 — Worst States for Heart Failure Readmission
# Business question: Which states need the most intervention?
# ════════════════════════════════════════════════════════════════════

df2 = query("""
    SELECT
        state,
        ROUND(AVG(score), 2) AS avg_rate,
        COUNT(DISTINCT hospital_name) AS hospitals
    FROM hospital_readmissions
    WHERE measure_name = 'Heart failure (HF) 30-Day Readmission Rate'
      AND score IS NOT NULL
    GROUP BY state
    ORDER BY avg_rate DESC
    LIMIT 20
""")

national_avg = 21.96

fig, ax = plt.subplots(figsize=(11, 7))

colors = [RED if v > national_avg else TEAL for v in df2["avg_rate"]]
bars   = ax.bar(df2["state"], df2["avg_rate"],
                color=colors, edgecolor="white", width=0.65)

ax.axhline(national_avg, linestyle="--", color=GOLD,
           linewidth=2, label=f"National avg {national_avg}%")

for bar, val in zip(bars, df2["avg_rate"]):
    ax.text(bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.1,
            f"{val}%", ha="center", fontsize=8.5,
            color=RED if val > national_avg else DARK)

ax.set_ylabel("Avg Heart Failure Readmission Rate (%)")
ax.set_title("Heart Failure 30-Day Readmission — Worst 20 States\nStates above national average highlighted in red",
             fontsize=13, fontweight="bold", pad=15)
ax.set_ylim(20, 24.5)
ax.legend(fontsize=10)
plt.xticks(rotation=35, ha="right")
plt.tight_layout()
plt.savefig(f"{CHARTS_DIR}/02_worst_states.png", bbox_inches="tight")
plt.close()
print("Chart 2 saved.")


# ════════════════════════════════════════════════════════════════════
# CHART 3 — Best vs Worst Hospitals (Heart Failure)
# Business question: How wide is the performance gap?
# ════════════════════════════════════════════════════════════════════

df3_best = query("""
    SELECT hospital_name, state, score, 'Best' AS category
    FROM hospital_readmissions
    WHERE measure_name = 'Heart failure (HF) 30-Day Readmission Rate'
      AND score IS NOT NULL AND denominator >= 100
    ORDER BY score ASC LIMIT 10
""")

df3_worst = query("""
    SELECT hospital_name, state, score, 'Worst' AS category
    FROM hospital_readmissions
    WHERE measure_name = 'Heart failure (HF) 30-Day Readmission Rate'
      AND score IS NOT NULL AND denominator >= 100
    ORDER BY score DESC LIMIT 10
""")

df3 = pd.concat([df3_best, df3_worst])
df3["label"] = df3["hospital_name"].str[:30] + " (" + df3["state"] + ")"

fig, ax = plt.subplots(figsize=(12, 8))

colors = [GREEN if c == "Best" else RED for c in df3["category"]]
bars   = ax.barh(df3["label"], df3["score"],
                 color=colors, edgecolor="white", height=0.65)

ax.axvline(21.96, linestyle="--", color=GOLD,
           linewidth=1.5, label="National avg 21.96%")

for bar, val in zip(bars, df3["score"]):
    ax.text(bar.get_width() + 0.2,
            bar.get_y() + bar.get_height() / 2,
            f"{val}%", va="center", fontsize=9)

from matplotlib.patches import Patch
ax.legend(handles=[
    Patch(facecolor=GREEN, label="Top 10 best"),
    Patch(facecolor=RED,   label="Top 10 worst"),
], loc="lower right")

ax.set_xlabel("30-Day Heart Failure Readmission Rate (%)")
ax.set_title("Best vs Worst Hospitals — Heart Failure Readmission\n15-point gap between top and bottom performers",
             fontsize=13, fontweight="bold", pad=15)
plt.tight_layout()
plt.savefig(f"{CHARTS_DIR}/03_best_vs_worst.png", bbox_inches="tight")
plt.close()
print("Chart 3 saved.")


# ════════════════════════════════════════════════════════════════════
# CHART 4 — Hospital Size vs Performance
# Business question: Do bigger hospitals perform better?
# ════════════════════════════════════════════════════════════════════

df4 = query("""
    SELECT
        CASE
            WHEN denominator < 100  THEN '1. Small\\n(<100)'
            WHEN denominator < 300  THEN '2. Medium\\n(100-299)'
            WHEN denominator < 600  THEN '3. Large\\n(300-599)'
            ELSE                         '4. Very Large\\n(600+)'
        END AS size_bucket,
        ROUND(AVG(score), 2)  AS avg_rate,
        ROUND(MIN(score), 2)  AS best_rate,
        ROUND(MAX(score), 2)  AS worst_rate,
        COUNT(*)              AS hospital_count
    FROM hospital_readmissions
    WHERE measure_name = 'Heart failure (HF) 30-Day Readmission Rate'
      AND score IS NOT NULL AND denominator IS NOT NULL
    GROUP BY size_bucket
    ORDER BY size_bucket
""")

fig, ax = plt.subplots(figsize=(9, 6))

bars = ax.bar(df4["size_bucket"], df4["avg_rate"],
              color=TEAL, edgecolor="white", width=0.5, alpha=0.9)

# Range lines
for i, (_, row) in enumerate(df4.iterrows()):
    ax.plot([i, i], [row["best_rate"], row["worst_rate"]],
            color=MUTED, linewidth=2)
    ax.scatter([i, i], [row["best_rate"], row["worst_rate"]],
               color=MUTED, s=40, zorder=5)

for bar, val in zip(bars, df4["avg_rate"]):
    ax.text(bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.1,
            f"{val}%", ha="center", fontsize=10, fontweight="bold")

ax.axhline(21.96, linestyle="--", color=GOLD,
           linewidth=1.5, label="National avg 21.96%")
ax.set_ylim(0, 35)
ax.set_ylabel("Heart Failure Readmission Rate (%)")
ax.set_title("Hospital Size vs Readmission Rate\nSize has almost no effect — protocols matter more than resources",
             fontsize=13, fontweight="bold", pad=15)
ax.legend()
plt.tight_layout()
plt.savefig(f"{CHARTS_DIR}/04_size_vs_performance.png", bbox_inches="tight")
plt.close()
print("Chart 4 saved.")


# ════════════════════════════════════════════════════════════════════
# CHART 5 — Chronic Underperformers
# Business question: Which hospitals consistently fail across conditions?
# ════════════════════════════════════════════════════════════════════

df5 = query("""
    SELECT
        hospital_name,
        city,
        state,
        COUNT(*) AS measures_worse,
        ROUND(AVG(score), 2) AS avg_score
    FROM hospital_readmissions
    WHERE compared_to_national = 'Worse than the National Rate'
      AND score IS NOT NULL
    GROUP BY hospital_name, city, state
    HAVING COUNT(*) >= 4
    ORDER BY measures_worse DESC, avg_score DESC
    LIMIT 15
""")

df5["label"] = df5["hospital_name"].str[:28] + "\n" + df5["city"] + ", " + df5["state"]

fig, ax = plt.subplots(figsize=(12, 8))

colors = [RED if v >= 6 else "#e67e73" for v in df5["measures_worse"]]
bars   = ax.barh(df5["label"][::-1], df5["measures_worse"][::-1],
                 color=colors[::-1], edgecolor="white", height=0.65)

for bar, val in zip(bars, df5["measures_worse"][::-1]):
    ax.text(bar.get_width() + 0.05,
            bar.get_y() + bar.get_height() / 2,
            f"{val} conditions", va="center", fontsize=9)

ax.set_xlabel("Number of Conditions Worse than National Rate")
ax.set_title("Chronic Underperformers — Hospitals Worse than National Rate\nAcross Multiple Conditions",
             fontsize=13, fontweight="bold", pad=15)

from matplotlib.patches import Patch
ax.legend(handles=[
    Patch(facecolor=RED,     label="6-7 conditions worse — critical"),
    Patch(facecolor="#e67e73", label="4-5 conditions worse — at risk"),
], loc="lower right")

plt.tight_layout()
plt.savefig(f"{CHARTS_DIR}/05_chronic_underperformers.png", bbox_inches="tight")
plt.close()
print("Chart 5 saved.")

print("\nAll 5 charts saved to charts/ folder.")
