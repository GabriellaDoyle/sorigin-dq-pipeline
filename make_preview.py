"""
Generate a static, SAP-branded preview image of the dashboard output.
Used as a backup appendix figure and a quick visual for review.
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pipeline.ingest import ingest_raw
from pipeline.quality import assess, summarise
from pipeline.clean import to_silver

# SAP Clean Minimal palette
SAP_BLUE = "#1B90FF"
SAP_LIGHT_BLUE = "#89D1FF"
MED_GRAY = "#999999"
DARK_GRAY = "#666666"
BLACK = "#000000"
WHITE = "#FFFFFF"
LIGHT_GRAY = "#EAECEE"

b = ingest_raw("data/raw_customer_data.csv")
a = assess(b)
s = summarise(a)

fig = plt.figure(figsize=(12, 7), facecolor=WHITE)
fig.suptitle(
    "S.Origin Customer Data Quality  |  Medallion Pipeline on SAP BTP",
    fontsize=16, fontweight="bold", color=BLACK, x=0.5, y=0.97,
)

# --- Top row: four metric cards ---
cards = [
    ("Records ingested", f"{s['total_records']}"),
    ("Clean on arrival", f"{s['clean_rate_pct']}%"),
    ("Recovered to Gold", f"{s['recovery_rate_pct']}%"),
    ("Quarantined", f"{s['quarantined_records']}"),
]
ax_cards = fig.add_axes([0.05, 0.70, 0.90, 0.18])
ax_cards.axis("off")
for i, (label, value) in enumerate(cards):
    x = i * 0.25
    box = FancyBboxPatch(
        (x + 0.01, 0.1), 0.22, 0.8,
        boxstyle="round,pad=0.01,rounding_size=0.03",
        linewidth=1, edgecolor=LIGHT_GRAY, facecolor="#FAFBFC",
        transform=ax_cards.transAxes,
    )
    ax_cards.add_patch(box)
    ax_cards.text(x + 0.12, 0.62, value, fontsize=26, fontweight="bold",
                  color=SAP_BLUE, ha="center", va="center",
                  transform=ax_cards.transAxes)
    ax_cards.text(x + 0.12, 0.28, label, fontsize=11, color=DARK_GRAY,
                  ha="center", va="center", transform=ax_cards.transAxes)

# --- Bottom left: pipeline outcome (funnel-style horizontal bars) ---
ax1 = fig.add_axes([0.07, 0.10, 0.38, 0.48])
stages = ["Ingested\n(Bronze)", "Recovered\n(Gold)", "Quarantined"]
vals = [s["total_records"], s["auto_remediable_records"], s["quarantined_records"]]
colors = [SAP_LIGHT_BLUE, SAP_BLUE, MED_GRAY]
bars = ax1.barh(stages[::-1], vals[::-1], color=colors[::-1], height=0.6)
for bar, v in zip(bars, vals[::-1]):
    ax1.text(v + 0.1, bar.get_y() + bar.get_height()/2, str(v),
             va="center", fontsize=12, fontweight="bold", color=BLACK)
ax1.set_title("Pipeline outcome", fontsize=12, fontweight="bold",
              color=BLACK, loc="left")
ax1.set_xlim(0, s["total_records"] + 2)
for spine in ["top", "right"]:
    ax1.spines[spine].set_visible(False)
ax1.tick_params(colors=DARK_GRAY)

# --- Bottom right: issues by quality dimension ---
ax2 = fig.add_axes([0.55, 0.10, 0.40, 0.48])
issues = s["issues_by_type"]
dims = list(issues.keys())
counts = list(issues.values())
order = sorted(range(len(counts)), key=lambda i: counts[i])
dims = [dims[i] for i in order]
counts = [counts[i] for i in order]
bars2 = ax2.barh(dims, counts, color=SAP_BLUE, height=0.6)
for bar, v in zip(bars2, counts):
    ax2.text(v + 0.05, bar.get_y() + bar.get_height()/2, str(v),
             va="center", fontsize=11, fontweight="bold", color=BLACK)
ax2.set_title("Issues by quality dimension (DAMA)", fontsize=12,
              fontweight="bold", color=BLACK, loc="left")
ax2.set_xlim(0, max(counts) + 1.5)
for spine in ["top", "right"]:
    ax2.spines[spine].set_visible(False)
ax2.tick_params(colors=DARK_GRAY)

fig.text(0.05, 0.03, "SAP Internal  |  DT502 Data Solutions Architecture  |  Proof of Concept",
         fontsize=9, color=DARK_GRAY)

fig.savefig("output/dashboard_preview.png", dpi=150, facecolor=WHITE,
            bbox_inches="tight")
print("saved output/dashboard_preview.png")
