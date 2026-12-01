-- =====================================================================
-- 02 FACTS
--   fact_disbursement        grain: one row per loan (transaction fact)
--   fact_portfolio_snapshot  grain: one row per loan per month-end
--                            (periodic snapshot - the basis of PAR)
--   fact_repayment           grain: one row per repayment transaction
-- =====================================================================

-- ------------------------------------------------------- disbursement
CREATE OR REPLACE TABLE fact_disbursement AS
WITH sched AS (
    SELECT loan_id,
           MAX(due_date)       AS maturity_date,
           SUM(principal_due)  AS scheduled_principal,
           SUM(interest_due)   AS scheduled_interest
    FROM stg_repayment_schedule
    GROUP BY loan_id
)
SELECT l.loan_id,
       CAST(strftime(l.disbursement_date, '%Y%m%d') AS INTEGER) AS date_key,
       l.disbursement_date,
       c.client_key,
       b.branch_key,
       p.product_key,
       o.officer_key,                          -- officer version valid on the disbursement date (SCD2 lookup)
       l.principal,
       l.term_months,
       l.annual_rate,
       l.loan_cycle,
       l.loan_cycle = 1                        AS is_first_cycle,
       s.maturity_date,
       s.scheduled_principal,
       s.scheduled_interest
FROM stg_loans l
JOIN dim_client  c ON c.client_id    = l.client_id
JOIN dim_branch  b ON b.branch_code  = l.branch_code
JOIN dim_product p ON p.product_code = l.product_code
JOIN dim_officer o ON o.officer_id   = l.officer_id
                  AND l.disbursement_date BETWEEN o.valid_from AND o.valid_to
JOIN sched s       ON s.loan_id      = l.loan_id;

-- -------------------------------------------------- portfolio snapshot
CREATE OR REPLACE TABLE fact_portfolio_snapshot AS
WITH month_ends AS (
    SELECT date AS month_end, date_key
    FROM dim_date
    WHERE is_month_end AND date BETWEEN DATE '2023-01-31' AND DATE '2025-12-31'
),
installments AS (
    SELECT s.loan_id, s.installment_no, s.due_date, s.principal_due, r.payment_date
    FROM stg_repayment_schedule s
    LEFT JOIN stg_repayments r ON r.loan_id = s.loan_id AND r.installment_no = s.installment_no
),
loan_months AS (                              -- every month-end a loan has been on the books
    SELECT f.loan_id, m.month_end, m.date_key
    FROM fact_disbursement f
    JOIN month_ends m ON m.month_end >= f.disbursement_date
),
position AS (
    SELECT lm.loan_id, lm.month_end, lm.date_key,
           SUM(i.principal_due) FILTER (WHERE i.payment_date IS NULL OR i.payment_date > lm.month_end)
                                                                                  AS outstanding_principal,
           SUM(i.principal_due) FILTER (WHERE i.due_date <= lm.month_end
                                          AND (i.payment_date IS NULL OR i.payment_date > lm.month_end))
                                                                                  AS arrears_principal,
           MIN(i.due_date)      FILTER (WHERE i.due_date <= lm.month_end
                                          AND (i.payment_date IS NULL OR i.payment_date > lm.month_end))
                                                                                  AS oldest_unpaid_due
    FROM loan_months lm
    JOIN installments i ON i.loan_id = lm.loan_id
    GROUP BY lm.loan_id, lm.month_end, lm.date_key
),
dpd AS (
    SELECT *,
           COALESCE(date_diff('day', oldest_unpaid_due, month_end), 0) AS days_past_due
    FROM position
    WHERE outstanding_principal > 0           -- fully repaid loans leave the book
),
with_wo AS (
    SELECT *,
           MIN(month_end) FILTER (WHERE days_past_due > 180)
               OVER (PARTITION BY loan_id)                              AS write_off_month
    FROM dpd
)
SELECT w.date_key,
       w.month_end,
       w.loan_id,
       f.client_key, f.branch_key, f.product_key, f.officer_key,
       date_diff('month', f.disbursement_date, w.month_end)            AS months_on_book,
       w.outstanding_principal,
       COALESCE(w.arrears_principal, 0)                                 AS arrears_principal,
       w.days_past_due,
       CASE WHEN w.days_past_due = 0    THEN '0 Current'
            WHEN w.days_past_due <= 30  THEN '1-30'
            WHEN w.days_past_due <= 60  THEN '31-60'
            WHEN w.days_past_due <= 90  THEN '61-90'
            WHEN w.days_past_due <= 180 THEN '91-180'
            ELSE '180+' END                                             AS par_bucket,
       COALESCE(w.month_end = w.write_off_month, FALSE)                 AS is_written_off
FROM with_wo w
JOIN fact_disbursement f ON f.loan_id = w.loan_id
WHERE w.write_off_month IS NULL OR w.month_end <= w.write_off_month;  -- off the books after write-off

-- ----------------------------------------------------------- repayment
CREATE OR REPLACE TABLE fact_repayment AS
WITH wo AS (
    SELECT loan_id, month_end AS write_off_month FROM fact_portfolio_snapshot WHERE is_written_off
)
SELECT r.payment_id,
       CAST(strftime(r.payment_date, '%Y%m%d') AS INTEGER)  AS date_key,
       r.payment_date,
       r.loan_id,
       f.client_key, f.branch_key, f.product_key, f.officer_key,
       r.installment_no,
       r.amount,
       s.principal_due                                      AS principal_part,
       r.amount - s.principal_due                           AS interest_part,
       r.channel,
       date_diff('day', s.due_date, r.payment_date)         AS days_late,
       wo.write_off_month IS NOT NULL
           AND r.payment_date > wo.write_off_month          AS is_recovery
FROM stg_repayments r
JOIN stg_repayment_schedule s ON s.loan_id = r.loan_id AND s.installment_no = r.installment_no
JOIN fact_disbursement f      ON f.loan_id = r.loan_id
LEFT JOIN wo                  ON wo.loan_id = r.loan_id;
