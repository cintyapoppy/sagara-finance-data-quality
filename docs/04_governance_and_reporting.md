# Part 4 — Reporting, Monitoring & Data Governance

## 4.1 DAMA-DMBOK dimensions and the Data Steward role

### Six data quality dimensions

| Dimension | Short definition | Example KPI for management |
| --- | --- | --- |
| Completeness | Required data is present | % active borrowers with phone, NIK and email filled (target ≥ 99%) |
| Uniqueness | Each real-world entity is recorded once | % NIKs linked to more than one customer_id (target 0%) |
| Timeliness | Data is available and current when needed | % disbursements posted to the GL within 1 hour (target ≥ 99%) |
| Validity | Data follows the defined format, type and range | % phone numbers and NIKs passing format rules (target ≥ 98%) |
| Accuracy | Data matches reality or a trusted source | % NIKs verified against Dukcapil with a matching name and birth date (target ≥ 97%) |
| Consistency | The same fact has the same value across systems | Monthly LMS vs GL disbursement gap (target ≤ 0.5%) |

### The Data Steward in an ISO 8000-based customer master data framework

ISO 8000 is about master data that can be trusted and exchanged. Data must meet a **written data requirement specification**, use **agreed terminology**, and carry **provenance** (where each value came from). The Data Steward makes that happen day to day for the customer domain.

Main responsibilities:

- **Maintain the data specification:** definition, format, allowed values and mandatory rules for each customer attribute (NIK, name, phone, address). This becomes the reference for validation.
- **Own the business glossary and data dictionary** so that terms like "active borrower" mean one thing in every system.
- **Govern DQ rules:** approve rules and thresholds; monitor scores on the scorecard.
- **Resolve issues and exceptions:** review Major/Critical cases (shared NIK, suspicious accounts) and decide which record becomes the golden record in a merge.
- **Record provenance and changes:** who changed what, when, from which source, so every value is traceable.
- **Bridge business and IT:** translate the Data Owner's needs into technical rules for data engineers, and explain technical impact to the business.
- **Support compliance:** with the DPO, ensure personal data classification, consent and retention follow UU PDP and OJK rules.

Typical role split: the **Data Owner** (for CRM: Head of Sales & Partnerships) is accountable and decides; the **Data Steward** runs and watches quality; the **Data Custodian / IT** manages storage, access and security.

## 4.2 Data quality scorecard and dashboard

### Monthly scorecard structure

The scorecard has four blocks: (1) overall DQ index and 3-month trend, (2) KPIs per dimension with red/amber/green status, (3) top 5 issues and their business impact, (4) progress of follow-up actions and owners.

| # | KPI | Calculation | Green | Amber | Red |
| --- | --- | --- | --- | --- | --- |
| 1 | Completeness of critical fields | Filled critical fields ÷ total critical fields × 100% | ≥ 99% | 97–99% | < 97% |
| 2 | Validity of contact & identity data | Records passing phone, email and NIK rules ÷ total × 100% | ≥ 98% | 95–98% | < 95% |
| 3 | Duplicate customer rate | Records sharing NIK or name + phone ÷ total customers × 100% | ≤ 0.3% | 0.3–1% | > 1% |
| 4 | LMS vs GL reconciliation gap | \|LMS disbursed − GL disbursed\| ÷ GL disbursed × 100% | ≤ 0.5% | 0.5–2% | > 2% |
| 5 | Posting timeliness | Disbursements in GL within SLA (1 h) ÷ total × 100% | ≥ 99% | 95–99% | < 95% |
| 6 | Referential integrity | Loans with a valid customer_id ÷ total loans × 100% | 100% | 99.5–100% | < 99.5% |
| 7 | DQ issues closed on time | Issues closed within SLA ÷ issues due × 100% | ≥ 90% | 75–90% | < 75% |
| 8 | Overall DQ index | Weighted average of KPIs 1–6 (weights by business impact) | ≥ 95 | 90–95 | < 90 |

### Dashboard design (Tableau or Power BI)

| Visual | Chart type | Metric | Audience |
| --- | --- | --- | --- |
| Data health summary | KPI cards with RAG status | DQ index and 6 main KPIs, this month vs last month | Management / directors |
| Quality trend | Line chart with target line | DQ index and score per dimension, last 12 months | Management, Data Governance Council |
| Issues by system × dimension | Heatmap | % rule violations per system (CRM, LMS, Partner API, App, Freshdesk) and dimension | Data Owners, Data Stewards |
| Top issues | Horizontal bar (Pareto) | Records failing each rule ID, largest first | Data Stewards, IT |
| Disbursement reconciliation | Waterfall / bridge | What explains the LMS → GL gap (cut-off, reversals, duplicates, other) | Finance |
| Records to follow up | Detail table with filters | customer_id / loan_id, failed rule, segment (Minor/Major/Critical), owner, issue age | Data Stewards, operations |

Supporting features: filters for period, source system and region; drill-down from KPI cards to the detail table; daily refresh; email alert when a KPI turns red.

## 4.3 Metadata and 6-month governance roadmap

Dataset chosen: **Customer profiles from the CRM (HubSpot)**, priority #1 in Part 1, because it is the reference for loans, collection and marketing.

### Business metadata

| Attribute | Value |
| --- | --- |
| Dataset name | CRM Customer Profile (`crm_customer_profile`) |
| Definition | One row per person registered as a Sagara Finance customer, with contact data and interaction history |
| Purpose | Single customer view, KYC, collection, segmentation and campaigns, customer counts |
| Data owner | Head of Sales & Partnerships |
| Data steward | Customer-domain Data Steward (Data Governance team), with Sales Ops |
| Main users | Sales, Collection, Marketing, Risk, Customer Experience, Data/BI |
| Sensitivity | **Confidential – personal data** (name, email, phone, NIK, birth date) under UU No. 27/2022 (UU PDP) |
| Legal basis | Customer consent and performance of the loan contract |
| Retention | While the account is active + 5 years after closure (per OJK record-keeping), then anonymised |
| Access | Sales/Collection: full for assigned customers; Marketing: masked contacts; analysts: pseudonymised; NIK: Risk & Compliance only |
| Related term | Active borrower = at least one loan in status Disbursed in the last 12 months |

### Technical metadata

| Field | Data type | Required | Source (HubSpot property) | Transformation / validation |
| --- | --- | --- | --- | --- |
| customer_id | VARCHAR(20) PK | Yes | `hs_object_id` | Unique, not null |
| full_name | VARCHAR(100) | Yes | `firstname` + `lastname` | Concatenate, TRIM, collapse spaces, Title Case |
| email | VARCHAR(100) | Yes | `email` | LOWER, TRIM, regex check |
| phone_number | VARCHAR(15) | Yes | `mobilephone` | Strip non-digits, `+62`/`62` → `0`, 10–13 digits |
| nik | CHAR(16) | Before approval | `nik` (custom) | 16 digits, unique, encrypted at rest, masked on display |
| birth_date | DATE | Before approval | `date_of_birth` (custom) | ISO date, age 21–65, consistent with NIK |
| gender | CHAR(1) | Before approval | `gender` (custom) | M/F, consistent with NIK day code |
| city | VARCHAR(50) | Yes | `city` | Mapped to city master (`jakarta`, `Jkt` → Jakarta) |
| owner_id | VARCHAR(20) | Yes | `hubspot_owner_id` | Must exist in the users table |
| created_at | TIMESTAMP | Yes | `createdate` | UTC → WIB (UTC+7) |
| updated_at | TIMESTAMP | Yes | `lastmodifieddate` | Watermark for incremental load |

Load: HubSpot API, daily at 02:00 WIB, incremental on `lastmodifieddate`. Lineage: HubSpot → staging → `crm_customer_profile` in the data warehouse. Technical contact: Data Engineering.

### 6-month roadmap

| Month | Policy | Process | Tools / automation | Team capability |
| --- | --- | --- | --- | --- |
| 1 | Set up the Data Governance Council; name owners and stewards for the 5 systems | Data catalog; first profiling of CRM and LMS | Scheduled Python profiling scripts | DAMA-DMBOK and DQ dimensions session for owners and stewards |
| 2 | DQ policy; definition of origination (Approved vs Disbursed volume) signed off by Finance | Issue reporting and escalation flow with SLA | DQ rules catalog v1 (phone, NIK, email, loan status) | Steward training: rules, root cause, cleansing |
| 3 | Business glossary; personal data classification (UU PDP) | Clean historical CRM data; daily LMS vs GL reconciliation | Automated checks in the pipeline (Great Expectations / dbt tests) | SQL and Python upskilling for analysts |
| 4 | Customer master data standard (golden record, merge rules) | Validation at input: HubSpot required fields, duplicate rules, OTP on phone | DQ dashboard and first monthly scorecard | Dashboard reading workshop for management |
| 5 | Access and retention policy | Extend to Merchant Partner API (JSON schema contract), App, Freshdesk | Alerts when a KPI turns red; schema-change monitoring on partner APIs | Data champions in each division |
| 6 | Review policies based on results | KPI review and next 6-month plan | Automated Clean / Minor / Major / Critical segmentation | Skills review and certification plan (e.g. CDMP) |

Targets at month 6: CRM DQ index ≥ 95, LMS vs GL gap ≤ 0.5%, and all five systems with an owner, steward, metadata and documented DQ rules.
