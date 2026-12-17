-- =====================================================================
-- Part 2.3b - Duplicate customers: same full_name AND phone_number
-- (exact match), with the number of duplicates per combination.
-- =====================================================================

SELECT
    full_name,
    phone_number,
    COUNT(*)     AS n_records,
    COUNT(*) - 1 AS n_duplicates,
    STRING_AGG(
        customer_id::TEXT,
        ', '
        ORDER BY customer_id
    ) AS customer_ids
FROM customers
WHERE full_name IS NOT NULL
  AND phone_number IS NOT NULL
GROUP BY
    full_name,
    phone_number
HAVING COUNT(*) > 1
ORDER BY n_records DESC, full_name;

-- Exact match treats "Budi" and "budi " as different people.
-- A normalised version catches formatting variants as well:
SELECT
    LOWER(TRIM(full_name))                      AS name_norm,
    REGEXP_REPLACE(phone_number, '\D', '', 'g') AS phone_norm,
    COUNT(*)                                    AS n_records
FROM customers
GROUP BY 1, 2
HAVING COUNT(*) > 1
ORDER BY n_records DESC;
