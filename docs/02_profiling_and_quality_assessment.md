# Part 2 — Data Profiling & Quality Assessment

## 2.1 Profiling a loan application extract

The Partnerships team shared this 5-row extract before any profiling (`data/sample_applications.csv`). It contains **13 data quality issues**. No row is fully clean: even row 1 stores the amount as text with thousand separators.

| Row | customer_id | email | birth_date | loan_amount | city |
| --- | --- | --- | --- | --- | --- |
| 1 | 3101 | dewi.lestari@mail.co.id | 1993-08-21 | 5.500.000 | Medan |
| 2 | 3102 | RIZKY@MAIL.CO.ID | 21/08/1993 | -75000 | medan |
| 3 | 3102 | rizky@mail | 1993-14-35 | 3000000 | Makassar |
| 4 | (empty) | agus.halim@mail.co.id | (empty) | 2000000 | Denpasar |
| 5 | 3104 | (empty) | 2004-06-01 | 888888888 | MKS |

### Issues and likely root causes

| # | Issue | Row / value | Dimension | Likely root cause |
| --- | --- | --- | --- | --- |
| 1 | customer_id 3102 appears twice with different content | Rows 2 & 3 | Uniqueness | No primary key / unique constraint; records merged from two systems (CRM and partner API) without deduplication |
| 2 | Same customer has conflicting attributes (birth date, email, city) | Row 2 vs 3 | Consistency | Profile updated in one system but not synced; no golden record |
| 3 | customer_id empty | Row 4 | Completeness | Application from a partner channel that failed customer matching |
| 4 | birth_date empty | Row 4 | Completeness | Field optional in the partner onboarding form |
| 5 | email empty | Row 5 | Completeness | Sign-up by phone number only; email not mandatory |
| 6 | Invalid email (no top-level domain) | Row 3: `rizky@mail` | Validity | No format validation on the form; manual entry by agent |
| 7 | Email in upper case | Row 2 | Consistency | No standardisation (lowercase) at input or ETL |
| 8 | Mixed date formats (DD/MM/YYYY vs ISO) | Row 2: `21/08/1993` | Consistency | Data from an Excel upload with a different locale |
| 9 | Impossible date (month 14, day 35) | Row 3 | Validity | Date stored as text, no DATE type or calendar check |
| 10 | Negative loan amount | Row 2: `-75000` | Validity | Reversal booked as a negative row in the same table, or typo |
| 11 | Unrealistic amount | Row 5: `888888888` | Accuracy | Placeholder/test value; no upper limit tied to loan products |
| 12 | Amount stored as text with thousand separators | Row 1: `5.500.000` | Consistency | Exported from an Indonesian-locale report; may be read as 5.5 |
| 13 | Non-standard city (lower case, abbreviation) | Row 2: `medan`; row 5: `MKS` | Consistency | Free-text field with no city master / dropdown |

**Timeliness cannot be assessed** because the extract has no application timestamp or `updated_at`. That gap is itself a finding.

### Data profiling vs data quality assessment

| Aspect | Data profiling | Data quality assessment (DQA) |
| --- | --- | --- |
| Question | "What does the data look like?" | "Is the data good enough for its purpose?" |
| Nature | Descriptive; no business rules needed | Evaluative; compares data with rules, standards and targets |
| Output | Column statistics, patterns, distributions, relationships | Scores per dimension, rule violations, business impact, recommendations |
| Order | First step | Uses profiling results |

Example: profiling finds "1 of 5 loan amounts is negative"; the assessment concludes "Validity of `loan_amount` = 80%, below the 99% target, so disbursement totals are at risk".

### Profiling techniques and example metrics

| Technique | What it checks | Example metric on this extract |
| --- | --- | --- |
| Column profiling | One column: type, empties, distinct values, min/max, mode | `customer_id`: 1 empty (20%), 3 distinct out of 4 filled |
| Pattern / format profiling | Character patterns and length | Email matches valid pattern: 3 of 4 (75%); ISO birth dates: 3 of 4 |
| Cross-column profiling | Rules between columns in one row | Age from `birth_date` between 21 and 65 (lending policy); amount > 0 when status is Disbursed |
| Cross-row / duplicate profiling | Duplicates and conflicts between rows | Duplicated `customer_id`: 2 of 4 filled rows; one customer with 2 cities |
| Cross-table (referential) profiling | Relationships between tables | Loans whose `customer_id` is not in the customer master: 8 of 600 (Part 2.3) |
| Distribution / outlier profiling | Spread and extreme values | `888888888` is far above the largest loan product (Rp 20M) |

## 2.2 Business Rules Matrix & Data Quality Rules Catalog

`phone_number` decides whether a borrower can be reached; `nik` decides whether the identity is real and unique. Both are critical in lending.

### Business Rules Matrix

| Field | Dependent business process | Impact if invalid | Stakeholders |
| --- | --- | --- | --- |
| phone_number | OTP login and loan agreement signing | Customer cannot sign; account takeover if the number belongs to someone else | Product, IT Security |
| phone_number | Repayment reminders and collection calls | Missed reminders, higher delinquency, calls to the wrong person | Collection, Customer Experience |
| phone_number | Marketing campaigns (WhatsApp/SMS) | Wasted SMS cost, contact without consent (UU PDP) | Marketing, DPO/Legal |
| nik | e-KYC and Dukcapil verification | Loan cannot be approved; regulatory breach | Risk & Compliance |
| nik | Credit scoring and SLIK/credit bureau checks | Wrong credit history, bad lending decisions | Credit Risk |
| nik | Fraud detection (one person, many accounts) | Multiple loans to one identity, promo abuse | Fraud, Marketing |
| nik | Single customer view and exposure limits | Total exposure per person under-counted | Risk, Data/BI |
| nik | Regulatory reporting (OJK) | Report rejected, possible sanctions | Finance, Compliance |

### Data Quality Rules Catalog

| Rule ID | Field | Rule | Dimension | Severity | Action when violated |
| --- | --- | --- | --- | --- | --- |
| PHN-01 | phone_number | Mandatory for every registered account | Completeness | High | Block form submission; legacy records flagged "needs update" at next login |
| PHN-02 | phone_number | Only digits after removing spaces, `-`, `(`, `)` | Validity | Medium | Auto-fix: strip non-digits |
| PHN-03 | phone_number | Stored in one format (`08…` or E.164 `628…`) | Consistency | Low | Auto-fix: convert `+62`/`62` prefix |
| PHN-04 | phone_number | 10–13 digits and a valid mobile prefix (`08x`) | Validity | High | Flag invalid; send to data steward / CS |
| PHN-05 | phone_number | Not a dummy number (`08123456789`, repeated digits) | Accuracy | High | Hold from campaigns and collection; manual check |
| PHN-06 | phone_number | One number used by at most N accounts (e.g. 2) | Uniqueness | High | Send to Fraud for investigation |
| PHN-07 | phone_number | OTP-verified before first disbursement | Accuracy | Critical | Block disbursement until verified |
| NIK-01 | nik | Mandatory before credit approval | Completeness | Critical | Block approval |
| NIK-02 | nik | Exactly 16 digits | Validity | Critical | Reject at input; legacy records to manual review |
| NIK-03 | nik | Digits 1–6 are a valid Kemendagri region code | Validity | High | Manual check against KTP image |
| NIK-04 | nik | Digits 7–12 form a valid date DDMMYY (women: DD + 40) | Validity | High | Manual check |
| NIK-05 | nik | Date and gender inside NIK match `birth_date` and `gender` | Consistency | High | Send to data steward |
| NIK-06 | nik | One NIK belongs to exactly one customer_id | Uniqueness | Critical | Hold all linked accounts; fraud investigation |
| NIK-07 | nik | Stored encrypted and masked; access restricted (UU PDP) | Validity (compliance) | Critical | Escalate to DPO / Security |

Severity: **Critical** stops a process or creates legal/fraud risk; **High** breaks a core business process; **Medium** reduces analysis accuracy; **Low** is cosmetic and safe to auto-fix.

## 2.3 SQL validation logic

Queries are in [`sql/`](../sql) and were tested on PostgreSQL 16 with the demo tables in `data/sql_demo/`.

| Check | File | Result on demo data |
| --- | --- | --- |
| Orphan loans (customer_id not in customers) | `01_orphan_loans.sql` | **8 of 600 loans** (98.67% integrity) |
| Duplicate customers (same name + phone) | `02_duplicate_customers.sql` | **3 combinations**, 1 duplicate each (e.g. customer 5096 and 5201) |
| Credit limit spikes (> 3× the 7-day average change) | `03_credit_limit_spikes.sql` | **4 typo spikes** (ACC004, ACC011, ACC019, ACC027), each 378–1,386× the normal change and reverted the next day |

Output shape of the orphan check: one row per orphan loan with `loan_id`, `customer_id`, `application_date`, `amount`. An empty result means referential integrity holds.

Note on the spike check: the day after each spike is also flagged (about 7×), because the correction is itself a large move. The `reverts_next_day` column marks the classic typo pattern, a jump followed by an opposite move.

## 2.4 Automated profiling with Python

`src/column_profile.py` contains `column_profile(df)`, which works on any DataFrame. Result on the 5-row extract:

| column | empty_count | distinct_count | most_frequent | frequency |
| --- | --- | --- | --- | --- |
| customer_id | 1 | 3 | 3102 | 2 |
| email | 1 | 4 | dewi.lestari@mail.co.id | 1 |
| birth_date | 1 | 4 | 1993-08-21 | 1 |
| loan_amount | 0 | 5 | 5.500.000 | 1 |
| city | 0 | 5 | Medan | 1 |

`city` has 5 distinct values for only 4 real cities, because `Medan`/`medan` are counted separately. When frequency is 1, "most frequent" is simply the first value and carries no meaning.

Email validation (regex: local part, `@`, domain, TLD of at least 2 letters):

| customer_id | email | email_status |
| --- | --- | --- |
| 3102 | RIZKY@MAIL.CO.ID | valid, needs lowercase |
| 3102 | rizky@mail | invalid format |
| 3104 | (empty) | empty |

Empty and invalid are reported separately: the first is a Completeness problem, the second a Validity problem.

## 2.5 Anomaly detection on customer age

Data (n = 13): 34, 29, 31, 27, 33, 30, 150, 28, 32, 35, −3, 29, 31 — script: `src/anomaly_detection.py`.

- **Mean** = 486 / 13 = **37.38**
- **Sample standard deviation** = √(14,851.08 / 12) = √1,237.59 = **35.18** (population SD = 33.80)
- **Z-score, |Z| > 2:** only **150** is flagged (Z = 3.20). **−3 is missed** (Z = −1.15) although it is clearly invalid.

### Why Z-score fails here

- **Masking:** the outlier 150 pulls the mean from 30.82 to 37.38 and inflates the SD, which hides −3.
- **Small n:** with n = 13 the largest possible |Z| is (n − 1)/√n = 3.33, and the SD estimate is unstable.
- **Normality assumption:** age, loan amounts and balances are usually skewed.
- **No business logic:** a negative age is invalid whatever its Z-score; a range rule (21–65 for lending) should run first.

### Robust alternatives

| Method | Calculation on this data | Result |
| --- | --- | --- |
| IQR (Tukey fences) | Q1 = 29, Q3 = 33, IQR = 4 → fences 23 to 39 | 150 and −3 flagged |
| Modified Z-score (median & MAD) | median = 31, MAD = 2, M = 0.6745 × (x − median) / MAD, threshold 3.5 | 150 (M = 40.1) and −3 (M = −11.5) flagged |
| Others | Generalized ESD, Isolation Forest, LOF for multivariate data | — |

### Types of anomalies in lending data

| Type | Meaning | Example |
| --- | --- | --- |
| Point anomaly | One value far from the rest, no context needed | A Rp 75M disbursement when the largest product limit is Rp 20M |
| Contextual anomaly | Normal in general, abnormal in its context | A Rp 15M loan is normal, but not for a 21-year-old first-time borrower whose limit was Rp 2M last week |
| Collective anomaly | Each record looks normal; the group does not | 30 new accounts from one device ID each take a Rp 500k paylater loan within an hour (fraud ring) |
