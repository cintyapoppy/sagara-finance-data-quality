# Part 5 — Integrated Case Study

Dataset: `data/case_study_loans.csv` — **55 loan records × 14 columns** (synthetic).
Program: `src/case_study_pipeline.py` (run with `--as-of 2026-12-16`). Every number on this page comes from that program.

**Result:** only **29 of 55 rows (52.7%) are clean**. 5 rows (9.1%) can be fixed automatically, 12 (21.8%) need manual verification, and 9 (16.4%) must be held from analysis and reporting.

## 5.1 Column profile

| Column | Empty | Distinct | Most frequent (count) | Note |
| --- | --- | --- | --- | --- |
| customer_id | 0 | 54 of 55 | 3004 (2) | One duplicated customer_id |
| loan_id | 0 | 55 | — | Unique; safe as a key |
| full_name | 0 | 55 | — | Looks unique, but `Yuni Saputra` and `yuni saputra` are the same person |
| gender | 4 | 2 | M (28) | Empty only for test accounts |
| email | 0 | 55 | — | Same hidden duplicate (upper-case copy) |
| phone_number | 5 | 49 | 081220576383 (2) | Empty: 3010 and 9001–9004 |
| nik | 5 | 48 | — (2 NIKs appear twice) | Empty: 3012 and 9001–9004 |
| birth_date | 4 | 50 | — | Includes `1998-02-29` and `1900-01-01` |
| registration_date | 0 | 46 | 2023-06-01 (4) | 4 test accounts registered the same day |
| city | 0 | 12 | Jakarta (9) | 12 values for 8 real cities (`palembang`, `jakarta`, `Jkt`, `SBY`) |
| loan_status | 0 | 4 | Disbursed (50) | Pending 2, Cancelled 2, Reversed 1 |
| loan_amount | 0 | 47 | 1,000 (4) | Min −250,000; max 75,000,000; median 7,600,000 |
| application_date | 0 | 51 | 2024-02-01 (4) | Includes `2031-07-15` (future) |
| channel | 0 | 4 | App (34) | Partner 10, Web 7, **Internal 4** |

## 5.2 Data quality issues found (19 types)

| # | Issue | Affected IDs | DAMA dimension | Detection |
| --- | --- | --- | --- | --- |
| 1 | Same customer_id twice, profile written differently; same amount on consecutive days (possible double loan) | 3004 (LN00004 & LN00051) | Uniqueness | Cross-record |
| 2 | Name not in Title Case | 3004 / LN00051 (`yuni saputra`) | Consistency | Single-column |
| 3 | Extra whitespace in name | 3043 (`  Siti   Rahmawati `) | Validity | Single-column |
| 4 | Email in upper case | 3004 / LN00051 | Consistency | Single-column |
| 5 | Invalid email format | 3007 (no TLD), 3021 (no `@`) | Validity | Single-column |
| 6 | Phone number missing | 3010; 9001–9004 | Completeness | Single-column |
| 7 | Phone not in standard format (`+62 812-…`) | 3023 | Consistency | Single-column |
| 8 | NIK missing | 3012; 9001–9004 | Completeness | Single-column |
| 9 | One NIK used by two different people | 3035 (Mega Kusuma) & 3036 (Mega Hidayat) | Uniqueness | Cross-record |
| 10 | Date inside NIK does not match `birth_date` | 3039, 3025, 3036 | Consistency | Cross-field |
| 11 | Gender code inside NIK does not match `gender` | 3041 (NIK says female, column says M) | Consistency | Cross-field |
| 12 | Birth date not on the calendar | 3015 (`1998-02-29`) | Validity | Single-column |
| 13 | Placeholder birth date (age > 120) | 3025 (`1900-01-01`) | Accuracy | Single-column (range) |
| 14 | Application date in the future / before registration | 3018 (`2031-07-15`); 3047 (applied 2021, registered 2022) | Validity / Timeliness | Single-column; cross-field |
| 15 | Negative amount on a Disbursed loan | 3020 (−250,000) | Validity | Cross-field |
| 16 | Amount above the largest product limit (Rp 20M) | 3049 (Rp 75,000,000) | Accuracy | Single-column (business rule) |
| 17 | Large loan Cancelled after approval | 3045 (Rp 18,500,000, the largest cancelled amount) | Accuracy / Consistency | Cross-field |
| 18 | Internal QA test accounts mixed with real customers | 9001–9004 (`@sagara.internal`, channel Internal, no NIK/phone/birth date, Rp 1,000 each) | Accuracy | Cross-record + cross-field |
| 19 | City not standardised | 3027 (`SBY`), 3030 (`jakarta`), 3033 (`Jkt`), 3004/LN00051 (`palembang`) | Consistency | Single-column |

Supporting findings:

- For 3035 / 3036, the date inside the shared NIK (`120783`) matches **3035's** birth date (1983-07-12), not 3036's (1989-01-30). The NIK most likely belongs to 3035 and was entered by mistake for 3036.
- Single-column profiling **misses** the 3004 duplicate: `full_name` and `email` show 55 distinct values. The duplicate only appears after normalisation (lowercase, trim) or a `customer_id` check, which shows why cross-record checks matter.
- Small Cancelled/Reversed loans (3016, 3028) are **not** quality issues: the status is a real business event. They are simply excluded from Net Origination (Part 3.3).

## 5.3 Segmentation scheme

Rules are checked from the most severe category to the least; a row gets the most severe category it matches.

| Segment | Membership criteria | Rows | customer_id |
| --- | --- | --- | --- |
| **Critical – Exclude/Hold** | NIK shared by > 1 customer; internal/test account (name contains test/QA, `.internal` email, channel Internal); negative amount; amount above product limit; Cancelled/Reversed ≥ Rp 5M | 9 (16.4%) | 3020, 3035, 3036, 3045, 3049, 9001–9004 |
| **Major Issue (manual verification)** | Duplicated customer_id; invalid email; NIK missing / invalid / inconsistent with birth date or gender; birth date missing, invalid or before 1920; phone missing; application date in the future or before registration; unknown status | 12 (21.8%) | 3004 (2 rows), 3007, 3010, 3012, 3015, 3018, 3021, 3025, 3039, 3041, 3047 |
| **Minor Issue (auto-fixable)** | Whitespace or casing in name; upper-case email; non-standard city; phone format not `08…` | 5 (9.1%) | 3023, 3027, 3030, 3033, 3043 |
| **Clean** | Passes every rule above | 29 (52.7%) | all others |

## 5.4 Classifying five cases

| Case | Segment | Reason |
| --- | --- | --- |
| 3043 – extra whitespace in name | **Minor Issue** | Trimming and collapsing spaces (`Siti Rahmawati`) does not change meaning; safe to auto-fix |
| 3027 – city `SBY` | **Minor Issue** | `SBY` is an unambiguous abbreviation of Surabaya; fix through a reference mapping table |
| 3035 & 3036 – same NIK, different names | **Critical – Exclude/Hold** | Possible duplicate identity, data entry error or fraud. Never merge automatically; hold both until verified against KTP. Evidence points to 3035 as the real owner |
| 3045 – Cancelled, Rp 18.5M | **Critical – Exclude/Hold** | If counted, origination is overstated; Finance must confirm whether it was really cancelled, reversed, or has the wrong status |
| 9001–9004 – QA test accounts | **Critical – Exclude/Hold** | Internal test accounts inflate customer and loan counts; exclude from customer analysis and financial reports |

## 5.5 Executive summary

> **To:** Head of Customer Experience
> **Subject:** Customer and loan data quality
>
> We reviewed 55 customer loan records. Only 53% are fully reliable; 31% need checking or correction, and 16% must be held from reports. The three most serious risks: (1) one ID card number is used by two different customers, a sign of identity error or fraud; (2) four internal test accounts are counted as real customers and loans; (3) one loan of Rp75 million was disbursed above our highest product limit of Rp20 million. Together, held records represent Rp97.9 million, or 22% of the amount disbursed. We recommend holding these records from this month's reports, verifying the affected customers with Risk and Sales, and adding automatic checks at registration and loan approval.

(112 words. Basis: disbursed total Rp441.3M; Disbursed loans in the Critical segment total Rp97.854M.)

## 5.6 How the program works

`src/case_study_pipeline.py` runs four steps and writes `outputs/case_study_segmented.csv`:

| Step | What it does | Result |
| --- | --- | --- |
| Basic profiling | Rows/columns, empty values per column, distinct `city` and `loan_status` | 55 × 14; empties in gender 4, phone 5, NIK 5, birth date 4 |
| Duplicates | Duplicated `customer_id`; NIK linked to more than one `customer_id` | 3004 (2 rows); NIK `5171015207830035` → 3035 & 3036 |
| Validity | Email regex, extra whitespace, NIK structure vs birth date and gender | Invalid email: 3007, 3021; whitespace: 3043; NIK issues: 3012, 3025, 3036, 3039, 3041, 9001–9004 |
| Segmentation | `classify(row)` → Clean / Minor / Major / Critical | 29 / 5 / 12 / 9 |

Design notes:

- All columns are read as text so NIK and phone numbers keep their leading zeros.
- The reference date is a parameter (`--as-of`) so results are reproducible.
- City list, product limit and the Rp 5M threshold are constants at the top of the file; in production they would come from reference tables approved by the data steward.
