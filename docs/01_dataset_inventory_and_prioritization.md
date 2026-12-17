# Part 1 — Dataset Inventory & Prioritization

**Result:** profile and fix the **CRM customer profiles first (score 4.6)**, then the **Loan Management System (4.5)**. Together they hold the customer identity and the money, the two areas where bad data costs the most.

## 1.1 Data catalog

Sagara Finance keeps customer and loan data in five systems.

| Dataset | Source system | Description | Format | Data owner | Update frequency | Estimated volume* |
| --- | --- | --- | --- | --- | --- | --- |
| Customer profiles & interactions | CRM (HubSpot) | Name, email, phone, NIK, city, sales/collection interactions | CRM objects (Contacts, Activities), pulled via REST API / CSV export | Sales & Partnerships | Real-time (manual input by agents) | ~350k profiles; ~4M activities/year |
| Loans, disbursements & repayments | Loan Management System (MySQL) | Applications, approval, disbursement, repayment schedule, loan status | Relational tables; daily posting file to the General Ledger | Finance & Credit Operations | Real-time; GL posting daily | ~2.5M loans/year; ~20M repayment events/year |
| App activity events | Mobile App Backend (PostgreSQL) | Login, KYC steps, simulation, checkout, repayment clicks | Event log tables | Product | Streaming | ~80M events/month |
| Partner merchant paylater orders | Merchant Partner API | Paylater orders created at partner merchants | JSON (schema owned by each partner) | Business Development | Daily batch | ~1.2M orders/year |
| Support tickets | Customer support (Freshdesk) | Complaints, category, SLA, conversation text | JSON via API; free text | Customer Experience | Real-time | ~150k tickets/year |

\*Volumes are assumptions for a mid-sized digital lender; no actual volumes were available.

## 1.2 Scoring scheme (1–5)

A higher score means "work on this earlier". Quality Risk is scored so that **5 = highest risk**, because a riskier dataset needs fixing sooner.

| Score | Business Impact | Quality Risk | Access Readiness |
| --- | --- | --- | --- |
| 1 | Supporting data, not used for decisions or reports | Almost no issues; system-generated with strong validation | No access yet; owner unclear; new agreement needed |
| 2 | Used by one team for internal operational reports | Small, rare issues (formatting, capitalization) | Access takes > 2 weeks; no documentation |
| 3 | Used across teams; drives operational KPIs | Moderate: 1–5% of rows affected, some manual input | Access on request (1–2 weeks); partial documentation |
| 4 | Drives revenue, customer experience or management reports | Frequent: > 5% of rows affected, heavy manual input or third-party data | Read-only access available (API/replica); responsive owner |
| 5 | Critical: financial/investor or regulator (OJK) reporting, personal data (UU PDP), fraud risk | Severe issues with existing business complaints or reconciliation gaps | Direct access, documented schema, owner ready to support |

**Combined score = 0.5 × Business Impact + 0.3 × Quality Risk + 0.2 × Access Readiness**

Business impact gets the largest weight. Access readiness gets the smallest, because it only affects how fast work can start, not how urgent it is.

## 1.3 Results and priority order

| Priority | Dataset | Business Impact | Quality Risk | Access Readiness | Combined |
| --- | --- | --- | --- | --- | --- |
| 1 | CRM (HubSpot) | 5 | 5 | 3 | **4.6** |
| 2 | Loan Management System | 5 | 4 | 4 | **4.5** |
| 3 | Merchant Partner API | 4 | 5 | 2 | **3.9** |
| 4 | Mobile App Backend | 3 | 3 | 5 | **3.4** |
| 5 | Freshdesk | 2 | 2 | 4 | **2.4** |

Business reasons:

1. **CRM** is the customer master used by every other system and the basis for KYC. Agents type data in manually, so duplicates, wrong phone numbers, shared NIKs and non-standard formats are common. It also holds personal data regulated by UU PDP.
2. **Loan Management System** is the source of disbursement and revenue figures for Finance, investors and OJK reporting. Its main risk is loan status (cancelled/reversed loans) and gaps against the General Ledger, not formatting.
3. **Merchant Partner API** affects revenue, but the data comes from outside parties whose JSON schema can change without notice. Access depends on each partner.
4. **Mobile App Backend** matters for product analytics but does not feed financial figures. Data is system-generated and easy to access.
5. **Freshdesk** supports customer service. It is mostly free text and has the smallest impact on financial decisions.
