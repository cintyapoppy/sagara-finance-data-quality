"""
Generate the synthetic datasets used in this project.

Sagara Finance is a FICTIONAL digital lending / paylater company.
Every name, NIK, phone number and amount below is randomly generated.
Data quality issues are injected on purpose so they can be profiled.

Outputs
-------
data/sample_applications.csv     5-row table used in Part 2 (profiling)
data/case_study_loans.csv        case-study dataset used in Part 5
data/sql_demo/customers.csv      tables used by the SQL checks (Part 2.3)
data/sql_demo/loans.csv
data/sql_demo/credit_limit_snapshot.csv

Usage
-----
    python src/generate_data.py
"""

from datetime import date, timedelta
from pathlib import Path
import random

import numpy as np
import pandas as pd

SEED = 42
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

MALE_FIRST = [
    "Adi", "Bayu", "Dimas", "Fikri", "Gilang", "Hafiz", "Irfan",
    "Kevin", "Lukas", "Naufal", "Raka", "Teguh", "Yoga", "Rizky",
]
FEMALE_FIRST = [
    "Anisa", "Citra", "Dinda", "Fitri", "Intan", "Laras", "Mega",
    "Nadia", "Putri", "Salsa", "Tiara", "Wulan", "Yuni", "Siti",
]
LAST = [
    "Pratama", "Saputra", "Hidayat", "Kusuma", "Lestari", "Nugraha",
    "Permana", "Rahmawati", "Santoso", "Setiawan", "Wibisono",
    "Halim", "Siregar", "Tanjung", "Wijayanti", "Maharani",
]
# City -> first 4 digits of the NIK region code (synthetic use only)
CITIES = {
    "Jakarta": "3174", "Bandung": "3273", "Surabaya": "3578",
    "Medan": "1275", "Makassar": "7371", "Semarang": "3374",
    "Denpasar": "5171", "Palembang": "1671",
}
CHANNELS = ["App", "App", "App", "Web", "Partner"]


def make_nik(city, birth, gender, serial):
    """NIK = 6-digit region + DDMMYY (female: DD + 40) + 4-digit serial."""
    day = birth.day + (40 if gender == "F" else 0)
    return (
        f"{CITIES[city]}{random.randint(1, 9):02d}"
        f"{day:02d}{birth.month:02d}{birth.year % 100:02d}"
        f"{serial:04d}"
    )


def email_of(first, last):
    return f"{first.lower()}.{last.lower()}@mail.co.id"


def build_case_study():
    random.seed(SEED)
    rows = []
    used_names = set()
    for i, cid in enumerate(range(3001, 3051)):
        gender = random.choice("MF")
        while True:  # unique names, so the only duplicates are injected
            first = random.choice(
                MALE_FIRST if gender == "M" else FEMALE_FIRST)
            last = random.choice(LAST)
            if (first, last) not in used_names:
                used_names.add((first, last))
                break
        city = random.choice(list(CITIES))
        birth = date(1975, 1, 1) + timedelta(days=random.randint(0, 9000))
        reg = date(2022, 1, 1) + timedelta(days=random.randint(0, 600))
        app = reg + timedelta(days=random.randint(10, 300))
        rows.append({
            "customer_id": str(cid),
            "loan_id": f"LN{cid - 3000:05d}",
            "full_name": f"{first} {last}",
            "gender": gender,
            "email": email_of(first, last),
            "phone_number": f"0812{random.randint(10_000_000, 99_999_999)}",
            "nik": make_nik(city, birth, gender, cid - 3000),
            "birth_date": birth.isoformat(),
            "registration_date": reg.isoformat(),
            "city": city,
            "loan_status": random.choices(
                ["Disbursed", "Pending"], weights=[9, 1])[0],
            "loan_amount": random.randrange(500_000, 15_000_000, 50_000),
            "application_date": app.isoformat(),
            "channel": random.choice(CHANNELS),
        })

    df = pd.DataFrame(rows).set_index("customer_id", drop=False)

    def put(cid, **kw):
        for k, v in kw.items():
            df.loc[cid, k] = v

    # ---- injected data quality issues -------------------------------
    # 3004: same customer recorded twice, second row badly formatted
    dup = df.loc["3004"].copy()
    dup["loan_id"] = "LN00051"
    dup["full_name"] = dup["full_name"].lower()
    dup["email"] = dup["email"].upper()
    dup["city"] = dup["city"].lower()
    dup["application_date"] = (
        date.fromisoformat(dup["application_date"]) + timedelta(days=1)
    ).isoformat()
    # invalid email formats
    put("3007", email=df.loc["3007", "email"].replace(
        "@mail.co.id", "@mailco"))                      # no TLD
    put("3021", email=df.loc["3021", "email"].replace(
        "@", "."))                                      # no @
    # completeness
    put("3010", phone_number=None)
    put("3012", nik=None)
    # invalid / placeholder dates
    put("3015", birth_date="1998-02-29")      # 1998 is not a leap year
    put("3025", birth_date="1900-01-01")      # placeholder
    put("3018", application_date="2031-07-15")  # in the future
    put("3047", application_date="2021-03-02",
        registration_date="2022-09-14")       # applied before registering
    # amounts
    put("3020", loan_amount=-250_000, loan_status="Disbursed")
    put("3045", loan_amount=18_500_000, loan_status="Cancelled")
    put("3049", loan_amount=75_000_000, loan_status="Disbursed")
    # legitimate (not an issue) cancelled / reversed loans
    put("3016", loan_status="Reversed", loan_amount=750_000)
    put("3028", loan_status="Cancelled", loan_amount=1_200_000)
    # formats
    put("3023", phone_number="+62 812-3300-1023")
    put("3027", city="SBY")
    put("3030", city="jakarta")
    put("3033", city="Jkt")
    put("3043", full_name="  Siti   Rahmawati ", gender="F",
        email="siti.rahmawati@mail.co.id")
    # 3036 re-uses the NIK of 3035 (different person)
    put("3036", nik=df.loc["3035", "nik"])
    # NIK does not match birth date (day and month swapped)
    b = date.fromisoformat(df.loc["3039", "birth_date"])
    if b.day <= 12 and b.day != b.month:
        swapped = b.replace(month=b.day, day=b.month)
    else:
        swapped = b.replace(day=3, month=11 if b.month != 11 else 10)
    put("3039", birth_date=swapped.isoformat())
    # NIK gender code does not match the gender column
    put("3041", gender="F" if df.loc["3041", "gender"] == "M" else "M")

    df = pd.concat([df, dup.to_frame().T]).reset_index(drop=True)

    # internal QA test accounts
    test_rows = [{
        "customer_id": str(9000 + k),
        "loan_id": f"LNT{k:04d}",
        "full_name": f"QA Test User {k}",
        "gender": None,
        "email": f"qa{k}@sagara.internal",
        "phone_number": None,
        "nik": None,
        "birth_date": None,
        "registration_date": "2023-06-01",
        "city": "Jakarta",
        "loan_status": "Disbursed",
        "loan_amount": 1_000,
        "application_date": "2024-02-01",
        "channel": "Internal",
    } for k in range(1, 5)]
    df = pd.concat([df, pd.DataFrame(test_rows)], ignore_index=True)
    df = df.sort_values(["customer_id", "loan_id"]).reset_index(drop=True)
    df.to_csv(DATA / "case_study_loans.csv", index=False)
    return df


def build_sample_applications():
    pd.DataFrame({
        "customer_id": ["3101", "3102", "3102", None, "3104"],
        "email": ["dewi.lestari@mail.co.id", "RIZKY@MAIL.CO.ID",
                  "rizky@mail", "agus.halim@mail.co.id", None],
        "birth_date": ["1993-08-21", "21/08/1993", "1993-14-35",
                       None, "2004-06-01"],
        "loan_amount": ["5.500.000", "-75000", "3000000",
                        "2000000", "888888888"],
        "city": ["Medan", "medan", "Makassar", "Denpasar", "MKS"],
    }).to_csv(DATA / "sample_applications.csv", index=False)


def build_sql_demo():
    rng = np.random.default_rng(SEED)
    out = DATA / "sql_demo"

    # customers (200) with 3 exact name + phone duplicates
    n = 200
    first = rng.choice(MALE_FIRST + FEMALE_FIRST, n)
    last = rng.choice(LAST, n)
    customers = pd.DataFrame({
        "customer_id": np.arange(5001, 5001 + n),
        "full_name": [f"{a} {b}" for a, b in zip(first, last)],
        "phone_number": [f"0813{x}" for x in
                         rng.integers(10_000_000, 99_999_999, n)],
        "region": rng.choice(["West", "Central", "East"], n),
    })
    dups = customers.sample(3, random_state=SEED).copy()
    dups["customer_id"] = np.arange(5201, 5204)
    customers = pd.concat([customers, dups], ignore_index=True)
    customers.to_csv(out / "customers.csv", index=False)

    # loans (600) with 8 orphan customer_ids that do not exist
    m = 600
    loans = pd.DataFrame({
        "loan_id": [f"L{i:06d}" for i in range(1, m + 1)],
        "customer_id": rng.choice(customers["customer_id"], m),
        "application_date": pd.to_datetime("2024-01-01")
        + pd.to_timedelta(rng.integers(0, 180, m), unit="D"),
        "amount": rng.integers(5, 150, m) * 100_000,
    })
    orphan_idx = rng.choice(m, 8, replace=False)
    loans.loc[orphan_idx, "customer_id"] = rng.integers(7000, 7100, 8)
    loans.to_csv(out / "loans.csv", index=False)

    # credit limit snapshot: 30 accounts x 60 days, 4 typo spikes
    days = pd.date_range("2024-03-01", periods=60, freq="D")
    recs = []
    for a in range(1, 31):
        limit = int(rng.integers(20, 80)) * 100_000
        for d in days:
            if rng.random() < 0.25:
                limit += int(rng.integers(-3, 4)) * 100_000
                limit = max(limit, 500_000)
            recs.append([d.date(), f"ACC{a:03d}", limit])
    snap = pd.DataFrame(recs, columns=[
        "snapshot_date", "account_id", "credit_limit"])
    # extra zero typed by mistake for one day, then corrected
    for acc, day in [("ACC004", 20), ("ACC011", 33),
                     ("ACC019", 41), ("ACC027", 52)]:
        mask = (snap["account_id"] == acc) & (
            snap["snapshot_date"] == days[day].date())
        snap.loc[mask, "credit_limit"] *= 10
    snap.to_csv(out / "credit_limit_snapshot.csv", index=False)


if __name__ == "__main__":
    (DATA / "sql_demo").mkdir(parents=True, exist_ok=True)
    build_sample_applications()
    cs = build_case_study()
    build_sql_demo()
    print(f"case_study_loans.csv: {cs.shape[0]} rows x {cs.shape[1]} cols")
    print("Synthetic data written to", DATA)
