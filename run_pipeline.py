"""
Pipeline entry point - runs the full Bronze -> Silver -> Gold flow from the
command line and prints a summary. Used for local runs and as the smoke test
in CI before deployment.

Usage:
    python run_pipeline.py [path_to_raw_csv]
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pipeline.ingest import ingest_raw
from pipeline.quality import assess, summarise
from pipeline.clean import to_silver
from pipeline.publish import publish


def run(raw_path: str = "data/raw_customer_data.csv") -> dict:
    # Bronze
    bronze = ingest_raw(raw_path)
    # Quality assessment
    assessed = assess(bronze)
    summary = summarise(assessed)
    # Silver
    silver = to_silver(assessed)
    # Gold
    result = publish(silver, summary)

    print("=" * 55)
    print("S.Origin Customer Data Quality Pipeline - run complete")
    print("=" * 55)
    print(f"Total records ingested   : {summary['total_records']}")
    print(f"Clean on arrival         : {summary['clean_records']} ({summary['clean_rate_pct']}%)")
    print(f"Auto-remediated to Gold  : {summary['auto_remediable_records']} ({summary['recovery_rate_pct']}%)")
    print(f"Quarantined for review   : {summary['quarantined_records']}")
    print("-" * 55)
    print("Issues by type:")
    for k, v in summary["issues_by_type"].items():
        print(f"  {k:<22}: {v}")
    print("-" * 55)
    print(f"Gold records written     : {result['gold_rows']} -> {result['gold_path']}")
    print(f"Quarantined records      : {result['quarantine_rows']} -> {result['quarantine_path']}")
    print(f"Quality report           : {result['report_path']}")
    return {"summary": summary, "result": result}


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "data/raw_customer_data.csv"
    run(path)
