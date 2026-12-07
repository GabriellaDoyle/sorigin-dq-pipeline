"""
Bronze layer - raw ingestion.

Reads the raw customer registration CSV exactly as collected, with NO
transformation. This mirrors the 'Bronze' tier of the medallion architecture
(Databricks, 2020), where raw data lands untouched so it remains fully
auditable and reprocessable.
"""

import pandas as pd


def ingest_raw(path: str) -> pd.DataFrame:
    """
    Load the raw free-text customer data into a DataFrame.

    The data is read as string dtype throughout so that nothing is silently
    coerced or reformatted at ingestion - preserving the raw record exactly
    as the visitor entered it on the iPad form.

    Args:
        path: Path to the raw CSV file.

    Returns:
        DataFrame containing the raw, unmodified records plus a surrogate
        ingestion id used for lineage tracking downstream.
    """
    df = pd.read_csv(path, dtype=str, keep_default_na=False)

    # Assign a stable record id for lineage across the Bronze/Silver/Gold tiers.
    df.insert(0, "record_id", range(1, len(df) + 1))

    # Normalise column names without touching values.
    df.columns = [c.strip().lower() for c in df.columns]

    return df


if __name__ == "__main__":
    raw = ingest_raw("data/raw_customer_data.csv")
    print(f"Ingested {len(raw)} raw records")
    print(raw.head())
