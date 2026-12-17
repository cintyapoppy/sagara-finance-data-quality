-- =====================================================================
-- Load the demo tables used by the SQL checks (PostgreSQL 14+)
-- Run from the repository root:
--   psql -d <your_db> -f sql/00_load_demo_data.sql
-- =====================================================================

DROP TABLE IF EXISTS loans;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS credit_limit_snapshot;

CREATE TABLE customers (
    customer_id   INTEGER,
    full_name     VARCHAR(100),
    phone_number  VARCHAR(20),
    region        VARCHAR(20)
);

CREATE TABLE loans (
    loan_id          VARCHAR(10),
    customer_id      INTEGER,
    application_date DATE,
    amount           NUMERIC(14, 2)
);

CREATE TABLE credit_limit_snapshot (
    snapshot_date DATE,
    account_id    VARCHAR(10),
    credit_limit  NUMERIC(14, 2)
);

\copy customers FROM 'data/sql_demo/customers.csv' WITH (FORMAT csv, HEADER true)
\copy loans FROM 'data/sql_demo/loans.csv' WITH (FORMAT csv, HEADER true)
\copy credit_limit_snapshot FROM 'data/sql_demo/credit_limit_snapshot.csv' WITH (FORMAT csv, HEADER true)

SELECT 'customers' AS table_name, COUNT(*) AS n_rows FROM customers
UNION ALL
SELECT 'loans', COUNT(*) FROM loans
UNION ALL
SELECT 'credit_limit_snapshot', COUNT(*) FROM credit_limit_snapshot;
