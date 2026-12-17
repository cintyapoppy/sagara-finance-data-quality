"""
Part 5 - Integrated case study: profile, validate and segment every row.

Steps
-----
1. Basic profiling   : rows/columns, empty values per column,
                       distinct values of city and loan_status
2. Duplicate checks  : duplicated customer_id, NIK used by more than
                       one customer_id
3. Validity checks   : invalid email format, extra whitespace in names,
                       NIK structure vs birth_date and gender
4. Segmentation      : classify(row) -> Clean / Minor Issue /
                       Major Issue / Critical - Exclude/Hold

Usage
-----
    python src/case_study_pipeline.py [--as-of YYYY-MM-DD]
"""

import argparse
from pathlib import Path
import re

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "case_study_loans.csv"
OUT = ROOT / "outputs"

# --------------------------------------------------------------------
# Reference values (in production these live in the data catalog and
# are approved by the data steward, not hard-coded)
# --------------------------------------------------------------------
STANDARD_CITIES = {
    "Jakarta", "Bandung", "Surabaya", "Medan",
    "Makassar", "Semarang", "Denpasar", "Palembang",
}
VALID_STATUS = {"Disbursed", "Pending", "Cancelled", "Reversed"}
MAX_PRODUCT_LIMIT = 20_000_000      # highest loan product ceiling
LARGE_CANCELLED = 5_000_000         # cancelled/reversed above this = hold
TEST_ACCOUNT = re.compile(r"\btest\b|dummy|qa\b", re.IGNORECASE)

EMAIL_PATTERN = re.compile(
    r"^[A-Za-z0-9._%+-]+"
    r"@[A-Za-z0-9-]+"
    r"(\.[A-Za-z0-9-]+)*"
    r"\.[A-Za-z]{2,}$"
)


# ====================================================================
# 1. Basic profiling
# ====================================================================
def basic_profile(df):
    print(f"Rows    : {df.shape[0]}")
    print(f"Columns : {df.shape[1]}")

    empty = df.isna() | df.apply(lambda s: s.str.strip().eq(""))
    print("\nEmpty values per column:")
    print(empty.sum().to_string())

    for col in ["city", "loan_status"]:
        print(f"\nDistinct values of {col}:")
        print(df[col].value_counts(dropna=False).to_string())


# ====================================================================
# 2. Duplicate checks
# ====================================================================
def duplicate_checks(df):
    dup_customer = df[df.duplicated("customer_id", keep=False)]
    print("\nDuplicated customer_id:")
    print(dup_customer[[
        "customer_id", "loan_id", "full_name", "email", "city",
    ]].to_string(index=False))

    nik_owners = (
        df.dropna(subset=["nik"])
        .groupby("nik")["customer_id"]
        .nunique()
    )
    shared = nik_owners[nik_owners > 1].index
    shared_nik = df[df["nik"].isin(shared)]
    print("\nNIK used by more than one customer_id:")
    print(shared_nik[[
        "nik", "customer_id", "full_name", "birth_date",
    ]].to_string(index=False))
    return set(dup_customer["customer_id"]), set(shared_nik["customer_id"])


# ====================================================================
# 3. Validity checks
# ====================================================================
def email_is_valid(value):
    if pd.isna(value):
        return False
    return bool(EMAIL_PATTERN.match(value.strip()))


def has_extra_whitespace(value):
    if pd.isna(value):
        return False
    return value != value.strip() or "  " in value


def nik_problem(row):
    """Return '' when the NIK is consistent, otherwise the reason."""
    nik = row["nik"]
    if pd.isna(nik):
        return "NIK empty"
    if not re.fullmatch(r"\d{16}", nik):
        return "NIK is not 16 digits"
    day, month = int(nik[6:8]), int(nik[8:10])
    nik_gender = "F" if day > 40 else "M"   # women: day + 40
    if day > 40:
        day -= 40
    if not (1 <= day <= 31 and 1 <= month <= 12):
        return "invalid date inside NIK"
    birth = row["birth_dt"]
    if pd.notna(birth) and (
        day != birth.day
        or month != birth.month
        or nik[10:12] != f"{birth.year % 100:02d}"
    ):
        return "NIK date != birth_date"
    if pd.notna(row["gender"]) and row["gender"] != nik_gender:
        return "NIK gender code != gender"
    return ""


def validity_checks(df):
    df["email_valid"] = df["email"].apply(email_is_valid)
    df["name_whitespace"] = df["full_name"].apply(has_extra_whitespace)
    df["amount"] = pd.to_numeric(df["loan_amount"], errors="coerce")
    for src, dst in [
        ("birth_date", "birth_dt"),
        ("registration_date", "reg_dt"),
        ("application_date", "app_dt"),
    ]:
        df[dst] = pd.to_datetime(
            df[src], errors="coerce", format="%Y-%m-%d"
        )
    df["nik_problem"] = df.apply(nik_problem, axis=1)

    print("\nInvalid email format:")
    print(df.loc[~df["email_valid"], [
        "customer_id", "email"]].to_string(index=False))
    print("\nExtra whitespace in full_name:")
    print(df.loc[df["name_whitespace"], [
        "customer_id", "full_name"]].to_string(index=False))
    print("\nNIK problems:")
    print(df.loc[df["nik_problem"] != "", [
        "customer_id", "nik_problem"]].to_string(index=False))
    return df


# ====================================================================
# 4. Segmentation
# ====================================================================
def make_classifier(dup_ids, shared_nik_ids, as_of):
    def classify(row):
        name = str(row["full_name"])
        email = str(row["email"])
        status = str(row["loan_status"]).strip()
        amount = row["amount"]
        phone = row["phone_number"]
        birth = row["birth_dt"]

        # ---- Critical - Exclude/Hold --------------------------------
        if row["customer_id"] in shared_nik_ids:
            return "Critical - Exclude/Hold"
        if (
            TEST_ACCOUNT.search(name)
            or email.lower().endswith(".internal")
            or row["channel"] == "Internal"
        ):
            return "Critical - Exclude/Hold"
        if pd.isna(amount) or amount < 0:
            return "Critical - Exclude/Hold"
        if amount > MAX_PRODUCT_LIMIT:
            return "Critical - Exclude/Hold"
        if status in {"Cancelled", "Reversed"} and amount >= LARGE_CANCELLED:
            return "Critical - Exclude/Hold"

        # ---- Major Issue (manual verification) ----------------------
        if row["customer_id"] in dup_ids:
            return "Major Issue"
        if not row["email_valid"]:
            return "Major Issue"
        if row["nik_problem"]:
            return "Major Issue"
        if pd.isna(birth) or birth.year < 1920:
            return "Major Issue"
        if pd.isna(phone):
            return "Major Issue"
        if (
            pd.isna(row["app_dt"])
            or row["app_dt"] > as_of
            or row["app_dt"] < row["reg_dt"]
        ):
            return "Major Issue"
        if status.title() not in VALID_STATUS:
            return "Major Issue"

        # ---- Minor Issue (safe to auto-fix) -------------------------
        if row["name_whitespace"] or name != name.title():
            return "Minor Issue"
        if email != email.lower():
            return "Minor Issue"
        if row["city"] not in STANDARD_CITIES:
            return "Minor Issue"
        if not re.fullmatch(r"08\d{8,11}", str(phone)):
            return "Minor Issue"
        if status not in VALID_STATUS:
            return "Minor Issue"

        return "Clean"

    return classify


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", default=None,
                    help="reference date (default: today)")
    args = ap.parse_args()
    as_of = (pd.Timestamp(args.as_of) if args.as_of
             else pd.Timestamp.today().normalize())

    # read everything as text: NIK and phone keep their leading zeros
    df = pd.read_csv(DATA, dtype=str)
    df.columns = df.columns.str.strip()

    print("=" * 60, "\n1. BASIC PROFILING\n" + "=" * 60)
    basic_profile(df)
    print("\n" + "=" * 60, "\n2. DUPLICATES\n" + "=" * 60)
    dup_ids, shared_nik_ids = duplicate_checks(df)
    print("\n" + "=" * 60, "\n3. VALIDITY\n" + "=" * 60)
    df = validity_checks(df)

    print("\n" + "=" * 60, "\n4. SEGMENTATION\n" + "=" * 60)
    classify = make_classifier(dup_ids, shared_nik_ids, as_of)
    df["segment"] = df.apply(classify, axis=1)
    counts = df["segment"].value_counts()
    summary = pd.DataFrame({
        "rows": counts,
        "pct": (counts / len(df) * 100).round(1),
    })
    print(summary.to_string())

    OUT.mkdir(exist_ok=True)
    keep = [c for c in df.columns
            if c not in {"birth_dt", "reg_dt", "app_dt", "amount"}]
    df[keep].to_csv(OUT / "case_study_segmented.csv", index=False)
    summary.to_csv(OUT / "segment_summary.csv")
    print(f"\nSaved: {OUT / 'case_study_segmented.csv'}")


if __name__ == "__main__":
    main()
