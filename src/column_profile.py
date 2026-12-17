"""
Part 2.4 - Automated column profiling and email validation.

column_profile(df) works on ANY DataFrame and returns, per column:
column name, empty count, distinct count, most frequent value and its
frequency. NaN/None AND blank strings are both counted as empty,
because both mean "not filled" for the business.

Usage
-----
    python src/column_profile.py
"""

from pathlib import Path
import re

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

EMAIL_PATTERN = re.compile(
    r"^[A-Za-z0-9._%+-]+"      # local part
    r"@[A-Za-z0-9-]+"          # domain name
    r"(\.[A-Za-z0-9-]+)*"      # optional sub-domains
    r"\.[A-Za-z]{2,}$"         # top-level domain (min 2 letters)
)


def column_profile(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for col in df.columns:
        s = df[col]
        empty = s.isna() | (s.astype(str).str.strip() == "")
        filled = s[~empty]
        vc = filled.value_counts()
        rows.append({
            "column": col,
            "empty_count": int(empty.sum()),
            "distinct_count": int(filled.nunique()),
            "most_frequent": vc.index[0] if len(vc) else None,
            "frequency": int(vc.iloc[0]) if len(vc) else 0,
        })
    return pd.DataFrame(rows)


def email_status(value) -> str:
    """Separate Completeness (empty) from Validity (bad format)."""
    if pd.isna(value) or str(value).strip() == "":
        return "empty"
    text = str(value).strip()
    if not EMAIL_PATTERN.match(text):
        return "invalid format"
    if text != text.lower():
        return "valid, needs lowercase"
    return "valid"


def main():
    # every column is read as text so raw values ("5.500.000",
    # "21/08/1993") are profiled exactly as they arrived
    df = pd.read_csv(
        ROOT / "data" / "sample_applications.csv", dtype=str
    )

    profile = column_profile(df)
    print("=== Column profile ===")
    print(profile.to_string(index=False))

    df["email_status"] = df["email"].apply(email_status)
    flagged = df.loc[
        df["email_status"] != "valid",
        ["customer_id", "email", "email_status"],
    ]
    print("\n=== Rows with email issues ===")
    print(flagged.to_string(index=False))

    out = ROOT / "outputs"
    out.mkdir(exist_ok=True)
    profile.to_csv(out / "sample_column_profile.csv", index=False)


if __name__ == "__main__":
    main()
