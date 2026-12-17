-- =====================================================================
-- Part 2.3c - Credit limit spikes
-- Flag accounts whose day-over-day change in credit_limit is more than
-- 300% (3x) of the average absolute change over the previous 7 days.
--
-- Logic
--   1. delta     = today's limit - yesterday's limit       (LAG)
--   2. abs_delta = |delta|  (jumps up AND down are suspicious)
--   3. avg_7d    = AVG(abs_delta) over the 7 previous rows,
--                  excluding today
--   4. flag when abs_delta > 3 * avg_7d and 7 days of history exist
-- =====================================================================

WITH daily_change AS (
    SELECT
        snapshot_date,
        account_id,
        credit_limit,
        credit_limit - LAG(credit_limit) OVER (
            PARTITION BY account_id
            ORDER BY snapshot_date
        ) AS delta
    FROM credit_limit_snapshot
),
rolling AS (
    SELECT
        *,
        ABS(delta) AS abs_delta,
        AVG(ABS(delta)) OVER w AS avg_abs_delta_7d,
        COUNT(delta)    OVER w AS n_history_days,
        LEAD(delta) OVER (
            PARTITION BY account_id
            ORDER BY snapshot_date
        ) AS next_delta
    FROM daily_change
    WINDOW w AS (
        PARTITION BY account_id
        ORDER BY snapshot_date
        ROWS BETWEEN 7 PRECEDING
                 AND 1 PRECEDING
    )
)
SELECT
    snapshot_date,
    account_id,
    credit_limit,
    delta,
    ROUND(avg_abs_delta_7d, 0) AS avg_abs_delta_7d,
    ROUND(
        abs_delta
        / NULLIF(avg_abs_delta_7d, 0),
        1
    ) AS ratio_vs_avg,
    -- jump followed by an opposite move = typical typo pattern
    (SIGN(delta) = -SIGN(next_delta)) AS reverts_next_day
FROM rolling
WHERE n_history_days = 7
  AND abs_delta > 0
  AND abs_delta > 3 * COALESCE(avg_abs_delta_7d, 0)
  AND abs_delta >= 1000000   -- ignore tiny moves on flat accounts
ORDER BY ratio_vs_avg DESC NULLS FIRST, account_id;

-- Note: if days can be missing, use a date-based window instead:
--   RANGE BETWEEN INTERVAL '7 days' PRECEDING
--             AND INTERVAL '1 day' PRECEDING
