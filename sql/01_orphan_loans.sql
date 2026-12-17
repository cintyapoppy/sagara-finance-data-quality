-- =====================================================================
-- Part 2.3a - Orphan records (referential integrity)
-- Every loan whose customer_id does NOT exist in customers.
--
-- Output: one row per orphan loan
--   loan_id | customer_id | application_date | amount
-- An empty result means referential integrity holds.
-- =====================================================================

-- Option 1: LEFT JOIN ... IS NULL
SELECT
    l.loan_id,
    l.customer_id,
    l.application_date,
    l.amount
FROM loans AS l
LEFT JOIN customers AS c
    ON l.customer_id = c.customer_id
WHERE c.customer_id IS NULL
ORDER BY l.loan_id;

-- Option 2: NOT EXISTS (NULL-safe, usually the most efficient plan)
SELECT
    l.loan_id
FROM loans AS l
WHERE NOT EXISTS (
    SELECT 1
    FROM customers AS c
    WHERE c.customer_id = l.customer_id
)
ORDER BY l.loan_id;

-- Summary for the scorecard: referential integrity rate
SELECT
    COUNT(*) AS total_loans,
    COUNT(*) FILTER (
        WHERE c.customer_id IS NULL
    ) AS orphan_loans,
    ROUND(
        100.0 * COUNT(c.customer_id)
        / COUNT(*),
        2
    ) AS integrity_pct
FROM loans AS l
LEFT JOIN customers AS c
    ON l.customer_id = c.customer_id;
