"""
Data quality assessment against DAMA quality dimensions.

Implements measurable rules for four of the core DAMA-DMBOK dimensions
(Henderson and Earley, 2017):
    - Completeness : are required fields present and meaningful?
    - Validity     : does the value conform to expected format/domain?
    - Consistency  : is the value formatted consistently across records?
    - Uniqueness   : are there duplicate records?

Each rule returns a boolean flag per record so issues can be counted,
visualised and traced back to source - supporting the 'measure data against
standards' principle of formal data quality management.
"""

import re
import pandas as pd

# UK postcode outward-code validation (simplified but realistic).
UK_POSTCODE_RE = re.compile(r"^[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}$", re.IGNORECASE)

# E.164-ish valid international phone pattern after stripping separators.
VALID_PHONE_RE = re.compile(r"^\+?\d{7,15}$")

# Valid ISO country calling codes we expect (sample set for the demo scope).
VALID_CALLING_CODES = ("+44", "+1", "+49", "+39", "+30", "+34", "+33", "+353")


def _strip_phone(phone: str) -> str:
    """Remove spaces, dashes, brackets and dots from a phone string."""
    return re.sub(r"[\s\-\(\)\.]", "", phone or "")


def flag_completeness(df: pd.DataFrame) -> pd.Series:
    """
    Completeness: a name is incomplete if blank or only an initial + surname
    (e.g. 'G. Hunter'), since a single initial cannot identify an individual.
    """
    def incomplete(name: str) -> bool:
        if not name or not name.strip():
            return True
        first_token = name.strip().split()[0]
        # Flag initials such as 'G.' or single-letter first tokens.
        return bool(re.fullmatch(r"[A-Za-z]\.?", first_token))

    return df["name"].apply(incomplete)


def flag_name_validity(df: pd.DataFrame) -> pd.Series:
    """
    Validity: a name containing digits or special characters is invalid
    (e.g. 'Bryan Burton#', 'Montgome5ry Rhoda').
    """
    return df["name"].apply(lambda n: bool(re.search(r"[^A-Za-z\s\.\-']", n or "")))


def flag_phone_validity(df: pd.DataFrame) -> pd.Series:
    """
    Validity: a phone number is invalid if its structure does not match the
    expected digit count for its region. This catches the malformed UK numbers
    in the raw data that carry the wrong number of national digits (e.g.
    '+4405034070899' and '+444-8712-651-397'), as well as numbers with no
    country code and no leading zero, which cannot be reliably dialled.
    """
    def invalid(phone: str) -> bool:
        stripped = _strip_phone(phone)
        if not VALID_PHONE_RE.fullmatch(stripped):
            return True
        # UK international: must be +44 followed by exactly 10 national digits.
        if stripped.startswith("+44"):
            return len(stripped) != 13
        # US/Canada: must be +1 followed by exactly 10 digits.
        if stripped.startswith("+1"):
            return len(stripped) != 12
        # Other recognised international codes: accept plausible length only.
        if stripped.startswith("+"):
            if not any(stripped.startswith(code) for code in VALID_CALLING_CODES):
                return True
            return not (9 <= len(stripped) <= 15)
        # No country code: only a UK national format (leading 0) is acceptable.
        return not stripped.startswith("0")

    return df["telephone"].apply(invalid)


def flag_address_encoding(df: pd.DataFrame) -> pd.Series:
    """
    Validity: an address containing replacement/placeholder characters ('?')
    indicates a character-encoding error (e.g. the Athens, Greece record).
    """
    return df["address"].apply(lambda a: "?" in (a or ""))


def flag_phone_consistency(df: pd.DataFrame) -> pd.Series:
    """
    Consistency: flag any phone number that is not stored in a single
    canonical format. Here we treat 'canonical' as E.164 (leading '+',
    no separators). Anything else is a consistency issue even if technically
    dialable.
    """
    def inconsistent(phone: str) -> bool:
        raw = phone or ""
        stripped = _strip_phone(raw)
        canonical = raw.startswith("+") and raw == stripped
        return not canonical

    return df["telephone"].apply(inconsistent)


def flag_uniqueness(df: pd.DataFrame) -> pd.Series:
    """
    Uniqueness: flag records whose (name, telephone) pair is duplicated.
    """
    key = df["name"].str.lower().str.strip() + "|" + df["telephone"].apply(_strip_phone)
    return key.duplicated(keep=False)


def assess(df: pd.DataFrame) -> pd.DataFrame:
    """
    Run all quality rules and return the input frame with one boolean
    'issue' column per rule, plus a total issue count per record and a
    'blocking' flag indicating issues that cannot be auto-remediated.

    Issue classification
    --------------------
    Auto-remediable (fixed in the Silver layer): phone_consistency,
    name_validity, uniqueness - these are formatting/cleaning fixes.

    Blocking (require manual review -> quarantine): completeness,
    phone_validity, address_encoding - the pipeline must not invent a
    missing name, guess a malformed number, or reconstruct corrupted text.
    """
    out = df.copy()
    out["issue_completeness"] = flag_completeness(df)
    out["issue_name_validity"] = flag_name_validity(df)
    out["issue_phone_validity"] = flag_phone_validity(df)
    out["issue_address_encoding"] = flag_address_encoding(df)
    out["issue_phone_consistency"] = flag_phone_consistency(df)
    out["issue_uniqueness"] = flag_uniqueness(df)

    issue_cols = [c for c in out.columns if c.startswith("issue_")]
    out["issue_count"] = out[issue_cols].sum(axis=1)

    blocking_cols = [
        "issue_completeness", "issue_phone_validity", "issue_address_encoding",
    ]
    out["blocking"] = out[blocking_cols].any(axis=1)
    return out


def summarise(assessed: pd.DataFrame) -> dict:
    """
    Produce headline quality metrics for the dashboard / reporting layer.
    """
    total = len(assessed)
    issue_cols = [
        c for c in assessed.columns
        if c.startswith("issue_") and c != "issue_count"
    ]
    clean_records = int((assessed["issue_count"] == 0).sum())
    blocked = int(assessed["blocking"].sum())
    remediable = total - blocked

    return {
        "total_records": total,
        "clean_records": clean_records,
        "records_with_issues": total - clean_records,
        "clean_rate_pct": round(100 * clean_records / total, 1) if total else 0.0,
        "auto_remediable_records": remediable,
        "quarantined_records": blocked,
        "recovery_rate_pct": round(100 * remediable / total, 1) if total else 0.0,
        "issues_by_type": {
            col.replace("issue_", ""): int(assessed[col].sum()) for col in issue_cols
        },
    }


if __name__ == "__main__":
    from ingest import ingest_raw

    raw = ingest_raw("data/raw_customer_data.csv")
    assessed = assess(raw)
    print(summarise(assessed))
