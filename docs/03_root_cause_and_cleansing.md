# Part 3 — Root Cause Analysis & Cleansing Strategy

## 3.1 Root cause analysis: LMS vs General Ledger gap

**Situation.** Finance reports that the monthly reconciliation between the Loan Management System (LMS) and the General Ledger (GL) shows a **3.6% gap in disbursed amount**. The gap changes direction and size every month.

**Reading the symptom.** A gap that keeps changing direction points to **several causes that partly cancel each other out**, not one systematic error (a fixed fee always missing would always push the same way). The investigation therefore has to go down to individual loans, not stay at monthly totals.

### Investigation steps

1. **Agree on definitions first.** Bring Finance and the LMS and GL owners together. Confirm that both sides measure the same thing: gross or net of admin fee and insurance, which loan statuses count, and which date drives the month (approval, disbursement, or posting date).
2. **Map the data lineage.** Trace a loan from approval → LMS → disbursement via bank API → daily GL posting file → GL, including schedules, transformations and manual steps.
3. **Reconcile at loan level.** FULL OUTER JOIN LMS and GL on `loan_id` and put every row in one bucket: LMS only, GL only, both but different amount, both but different month.
4. **Quantify each bucket.** Build a bridge from the LMS total to the GL total showing how many rupiah each bucket explains. Repeat for 3–6 months to see which bucket drives the swings.
5. **Find root causes** per bucket with a Fishbone, then 5 Whys on the largest bucket.
6. **Validate** with a sample of loans and confirm with the process owners.
7. **Fix and control:** fix at the source, add an automated daily reconciliation with a tolerance (e.g. ≤ 0.5%), and track it on the DQ scorecard.

### Fishbone: candidate causes

| Category | Hypothesis | Why the direction can change | How to test |
| --- | --- | --- | --- |
| Timing (cut-off) | LMS books at approval, GL at bank transfer confirmation; month-end loans land in different months | This month LMS is higher, next month GL catches up | Compare dates for loans approved on the last 3 days of each month |
| Status changes | Cancelled/reversed disbursements updated in one system only, or late | Depends on how many reversals happen that month | Match loans with status Cancelled/Reversed in both systems |
| Value definition | Admin fee, insurance or tax deducted before transfer in one system but not the other | Depends on the product mix each month | Recalculate a sample from its components |
| Integration | Posting file fails, times out, or is sent twice | Failure → GL lower; resend → GL higher | Posting job logs, daily row counts, duplicate `loan_id` in GL |
| People / process | Manual journals in the GL; partner loans booked only in GL | Depends on manual adjustments that month | List of manual journals without an LMS reference |
| Master data | Product codes mapped to the wrong GL account | Changes when new products launch | Review the product → GL mapping table |

### 5 Whys on the dominant cause

1. Why do LMS and GL differ? → Part of the loans approved in March are booked in the GL in April.
2. Why in April? → The GL books on bank transfer confirmation, the LMS on approval.
3. Why is confirmation late? → Transfers to some banks after 21:00 are only confirmed the next business day.
4. Why does the report not account for this? → There is no shared cut-off rule and no "disbursement in transit" account.
5. Why is there no rule? → Nobody owns the definition of "disbursed" or the reconciliation process.

**Root cause:** no agreed definition and cut-off rule for "disbursed" across systems, rather than data entry mistakes.

## 3.2 Cleansing plan for the application extract

Of the 5 rows in Part 2.1, only row 1 (3101) can be used after an automatic fix. The other 4 need manual verification or must be held from reporting.

**Principles:** never overwrite the raw data; clean in a staging copy; log every change (old value, new value, rule, time); go from the safest step to the riskiest.

### Steps

1. **Back up and baseline:** copy the table; record row count (5) and total amount.
2. **Automatic standardisation:** trim spaces, lowercase emails, map cities to standard names, convert amounts to numbers, dates to ISO `YYYY-MM-DD`.
3. **Validate** with the rules below and flag each row.
4. **Handle by flag:** auto-fix, send for manual verification, or hold from reporting.
5. **Deduplicate** customer 3102 after the data steward decides the correct values (golden record).
6. **Reconcile after cleansing:** compare row count and total with the baseline; every difference must be explained by the log.
7. **Prevent at the source:** mandatory, unique `customer_id`; validated email and dates on the form; city dropdown; numeric amount capped by the product limit.

### Rules and handling

| Issue | Rows | Validation rule | Handling |
| --- | --- | --- | --- |
| Amount as text `5.500.000` | 3101 | `loan_amount` is numeric | **Auto-fix**: remove separators → 5500000 |
| Upper-case email | 3102 (row 2) | email = lower(email) | **Auto-fix** |
| Lower-case / abbreviated city | 3102 (`medan`), 3104 (`MKS`) | city in city master | **Auto-fix** via mapping table (`medan` → Medan, `MKS` → Makassar) |
| Date as DD/MM/YYYY | 3102 (`21/08/1993`) | ISO date | **Auto-fix only because 21 > 12 makes the order unambiguous**; ambiguous dates (e.g. 05/08) go to manual check |
| Impossible date | 3102 (`1993-14-35`) | valid calendar date; age 21–65 | **Manual verification**; set NULL meanwhile, never guess |
| Duplicated customer_id with conflicting data | 3102 (rows 2 & 3) | `customer_id` unique | **Manual verification** by data steward, then merge |
| Invalid email | 3102 (`rizky@mail`) | email matches regex | **Manual verification** / ask the customer; does not block financial reporting |
| Negative amount | 3102 (`-75000`) | amount > 0; reversals in their own table | **Hold from reporting** and confirm with Finance |
| Empty customer_id | row 4 | mandatory and present in CRM | **Manual verification**: match to CRM by email; amount counted but labelled "unidentified customer" |
| Empty birth_date | row 4 | mandatory before approval | Flag; **do not impute** |
| Empty email | 3104 | mandatory for registered accounts | Flag and ask customer to complete; does not block reporting |
| Unrealistic amount | 3104 (`888888888`) | amount ≤ highest product limit (Rp 20M) | **Hold from reporting** + manual verification |

### Status after the plan

| Row | Final status |
| --- | --- |
| 3101 | Clean after auto-fix (amount format) |
| 3102 (rows 2 & 3) | Held: duplicate, invalid date, invalid email, negative amount; waits for steward and Finance |
| (empty) – Agus Halim | Used with "unidentified customer" label until matched in CRM |
| 3104 | Held from reporting because of `888888888`; city auto-fixed |

**Success criteria:** 0 duplicated or empty `customer_id`, 100% of dates and amounts in standard format, ≥ 98% valid emails, no negative or out-of-policy amounts in disbursement reports.

## 3.3 Conflicting business rules

Finance asks to validate two rules:

- **Rule A:** "Every approved loan, whatever its status, counts in monthly loan origination because it reflects total lending activity."
- **Rule B:** "Origination reported to investors must reflect funds actually disbursed to borrowers."

### Why they conflict

They use one word, "origination", for two different things: **approved volume** (lending activity) and **disbursed volume** (money that actually left the company). For a Rp 18.5M loan that was approved and then **Cancelled** or **Reversed**:

- Rule A says it counts, because it was approved activity.
- Rule B says it does not count, because no money reached the borrower (or it came back).
- If one "monthly origination" number serves both purposes, Rule A overstates what investors see. The larger the cancelled/reversed amounts, the bigger the overstatement, with legal and reputational risk.
- In the data, the same row must be both "in" and "out", so no single validation rule can satisfy both.

### What I would do as a Data Quality Analyst

I would **not pick one rule myself**. Defining origination is a business and accounting decision owned by Finance, not by the data team.

1. **Document the conflict with evidence:** count and amount of cancelled/reversed loans per month, and the difference between Rule A and Rule B totals.
2. **Escalate to the data owner** (Finance Controller / CFO) and the data governance forum, with the impact of each option.
3. **Propose a solution:** two metrics with separate names and definitions in the business glossary: **Approved Volume** (all approved loans, for sales performance) and **Disbursed Volume / Net Origination** (status Disbursed, minus reversals) for investor and regulator reports.
4. **Get a written decision**, then turn it into DQ rules (e.g. "Net Origination = status Disbursed only") and update dashboards, metadata and the rules catalog.
5. **Monitor:** Net Origination must reconcile with outgoing bank transfers within the agreed tolerance.

Until a decision is made, investor reports should use the conservative definition (Rule B), and large cancelled/reversed loans should be flagged for review.
