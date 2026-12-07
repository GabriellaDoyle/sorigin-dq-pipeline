"""
Silver layer - cleaning, standardisation and validation.

Transforms the raw Bronze records into a cleaned, conformed dataset:
    - Names split into first/last and stripped of invalid characters
    - Phone numbers normalised toward E.164
    - Addresses collapsed to a single line and encoding errors flagged
    - UK postcode extracted and validated where present

Every transformation is additive: original raw values are retained alongside
cleaned values so lineage (what changed, and why) is fully transparent.
"""

import re
import pandas as pd

from .quality import _strip_phone, UK_POSTCODE_RE, VALID_CALLING_CODES


def clean_name(name: str) -> tuple[str, str]:
    """Strip invalid characters and split into (first, last) best-effort."""
    if not name:
        return "", ""
    # Remove digits and stray symbols (keep letters, spaces, hyphen, apostrophe).
    cleaned = re.sub(r"[^A-Za-z\s\.\-']", "", name).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    parts = cleaned.split(" ")
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], " ".join(parts[1:])


def normalise_phone(phone: str) -> str:
    """
    Normalise a phone number toward E.164 where possible.

    - Strips separators.
    - Converts UK national format (leading '0') to '+44'.
    - Leaves clearly invalid numbers untouched (they are flagged by the
      quality layer rather than silently 'fixed' - fixing at source is the
      correct remedy, not guessing).
    """
    stripped = _strip_phone(phone)
    if not stripped:
        return ""
    # UK national to international.
    if stripped.startswith("0"):
        return "+44" + stripped[1:]
    # Already plausible international.
    if stripped.startswith("+") and any(
        stripped.startswith(code) for code in VALID_CALLING_CODES
    ):
        return stripped
    return stripped  # unresolved - preserved as-is for manual review


def clean_address(address: str) -> str:
    """Collapse multi-line addresses to a single comma-separated line."""
    if not address:
        return ""
    one_line = re.sub(r"[\r\n]+", ", ", address)
    one_line = re.sub(r"\s*,\s*", ", ", one_line)
    return re.sub(r"\s+", " ", one_line).strip().strip(",").strip()


def extract_postcode(address: str) -> str:
    """Extract and validate a UK-style postcode from an address, if present."""
    if not address:
        return ""
    # Look at the last comma-separated chunks for a postcode-shaped token.
    candidates = re.findall(r"[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}", address.upper())
    for cand in candidates:
        if UK_POSTCODE_RE.fullmatch(cand.replace(" ", "")):
            return cand
    return ""


def to_silver(assessed: pd.DataFrame) -> pd.DataFrame:
    """Build the Silver (cleaned) dataset from an assessed Bronze frame."""
    silver = assessed.copy()

    names = silver["name"].apply(clean_name)
    silver["first_name"] = names.apply(lambda x: x[0])
    silver["last_name"] = names.apply(lambda x: x[1])
    silver["phone_e164"] = silver["telephone"].apply(normalise_phone)
    silver["address_clean"] = silver["address"].apply(clean_address)
    silver["postcode"] = silver["address"].apply(extract_postcode)

    # A record is 'conformed' (promoted to Gold) if it has no BLOCKING issue.
    # Formatting/consistency issues are remediated above, so they do not block
    # promotion; only genuine validity/completeness failures send a record to
    # quarantine for manual review.
    silver["conformed"] = ~silver["blocking"]
    return silver
