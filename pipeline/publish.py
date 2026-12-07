"""
Gold layer - business-ready output.

Splits the Silver dataset into:
    - a 'gold' table of conformed, business-ready records
    - a 'quarantine' table of records needing manual review

and writes both to disk alongside a machine-readable quality report.
This mirrors the Gold tier of the medallion architecture, delivering clean,
trustworthy data to downstream consumers (dashboards, CRM, follow-up).
"""

import json
import pandas as pd

GOLD_COLS = [
    "record_id", "first_name", "last_name", "phone_e164", "address_clean", "postcode",
]


def to_gold(silver: pd.DataFrame) -> pd.DataFrame:
    """Return only conformed, business-ready records."""
    return silver.loc[silver["conformed"], GOLD_COLS].reset_index(drop=True)


def to_quarantine(silver: pd.DataFrame) -> pd.DataFrame:
    """Return records with issues, keeping the issue flags for triage."""
    issue_cols = [
        c for c in silver.columns
        if c.startswith("issue_") and c != "issue_count"
    ]
    cols = ["record_id", "name", "telephone", "address"] + issue_cols + ["issue_count"]
    return silver.loc[~silver["conformed"], cols].reset_index(drop=True)


def publish(silver: pd.DataFrame, summary: dict, outdir: str = "output") -> dict:
    """Write gold, quarantine and quality report to the output directory."""
    import os
    os.makedirs(outdir, exist_ok=True)

    gold = to_gold(silver)
    quarantine = to_quarantine(silver)

    gold_path = os.path.join(outdir, "gold_customers.csv")
    quar_path = os.path.join(outdir, "quarantine_customers.csv")
    report_path = os.path.join(outdir, "quality_report.json")

    gold.to_csv(gold_path, index=False)
    quarantine.to_csv(quar_path, index=False)
    with open(report_path, "w") as f:
        json.dump(summary, f, indent=2)

    return {
        "gold_path": gold_path,
        "quarantine_path": quar_path,
        "report_path": report_path,
        "gold_rows": len(gold),
        "quarantine_rows": len(quarantine),
    }
