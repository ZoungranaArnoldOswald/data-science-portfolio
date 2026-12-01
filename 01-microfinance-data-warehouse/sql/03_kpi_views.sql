-- =====================================================================
-- 03 KPI VIEWS  - the semantic layer that BI tools (Power BI, Metabase,
-- Streamlit...) read. Definitions follow common microfinance practice:
--   Gross loan portfolio (GLP) = outstanding principal of loans not written off
--   PAR n   = outstanding principal of loans with > n days past due / GLP
--   Write-off ratio (12m) = write-offs over the last 12 months / average GLP
-- =====================================================================

CREATE OR REPLACE VIEW vw_portfolio_monthly AS
WITH snap AS (
    SELECT month_end,
           COUNT(*)                   FILTER (WHERE NOT is_written_off)                      AS active_loans,
           SUM(outstanding_principal) FILTER (WHERE NOT is_written_off)                      AS gross_portfolio,
           COALESCE(SUM(outstanding_principal) FILTER (WHERE NOT is_written_off AND days_past_due > 0), 0)  AS par1_amount,
           COALESCE(SUM(outstanding_principal) FILTER (WHERE NOT is_written_off AND days_past_due > 30), 0) AS par30_amount,
           COALESCE(SUM(outstanding_principal) FILTER (WHERE NOT is_written_off AND days_past_due > 90), 0) AS par90_amount,
           COALESCE(SUM(outstanding_principal) FILTER (WHERE is_written_off), 0)             AS write_off_amount
    FROM fact_portfolio_snapshot
    GROUP BY month_end
),
disb AS (
    SELECT last_day(disbursement_date) AS month_end, COUNT(*) AS loans_disbursed, SUM(principal) AS amount_disbursed
    FROM fact_disbursement
    GROUP BY 1
)
SELECT s.month_end,
       s.active_loans,
       s.gross_portfolio,
       ROUND(s.gross_portfolio / s.active_loans)                    AS avg_outstanding_per_loan,
       s.par1_amount  / s.gross_portfolio                           AS par1,
       s.par30_amount / s.gross_portfolio                           AS par30,
       s.par90_amount / s.gross_portfolio                           AS par90,
       s.write_off_amount,
       SUM(s.write_off_amount) OVER w12 / AVG(s.gross_portfolio) OVER w12 AS write_off_ratio_12m,
       d.loans_disbursed,
       d.amount_disbursed
FROM snap s
LEFT JOIN disb d USING (month_end)
WINDOW w12 AS (ORDER BY s.month_end ROWS BETWEEN 11 PRECEDING AND CURRENT ROW)
ORDER BY s.month_end;

-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_branch_monthly AS
SELECT s.month_end, b.branch_code, b.branch_name, b.region, b.zone,
       COUNT(*)                                                                   AS active_loans,
       SUM(s.outstanding_principal)                                               AS gross_portfolio,
       COALESCE(SUM(s.outstanding_principal) FILTER (WHERE s.days_past_due > 30), 0)
           / SUM(s.outstanding_principal)                                         AS par30
FROM fact_portfolio_snapshot s
JOIN dim_branch b USING (branch_key)
WHERE NOT s.is_written_off
GROUP BY ALL;

-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_branch_scorecard AS          -- latest month-end, ranked
WITH latest AS (SELECT MAX(month_end) AS m FROM fact_portfolio_snapshot),
cur AS (
    SELECT * FROM vw_branch_monthly WHERE month_end = (SELECT m FROM latest)
),
prev AS (
    SELECT branch_code, par30 AS par30_12m_ago
    FROM vw_branch_monthly WHERE month_end = (SELECT last_day((SELECT m FROM latest) - INTERVAL 12 MONTH))
)
SELECT c.branch_code, c.branch_name, c.region, c.zone, c.active_loans, c.gross_portfolio,
       c.par30, p.par30_12m_ago, c.par30 - p.par30_12m_ago AS par30_change_pts,
       RANK() OVER (ORDER BY c.par30 DESC) AS risk_rank
FROM cur c LEFT JOIN prev p USING (branch_code)
ORDER BY c.par30 DESC;

-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_officer_scorecard AS         -- loans attributed to the disbursing officer
WITH latest AS (SELECT MAX(month_end) AS m FROM fact_portfolio_snapshot)
SELECT o.officer_id,
       o.officer_name,
       cur.branch_code                                                          AS current_branch,
       date_diff('month', o.hire_date, (SELECT m FROM latest))                  AS tenure_months,
       COUNT(*)                                                                 AS active_loans,
       SUM(s.outstanding_principal)                                             AS portfolio,
       COALESCE(SUM(s.outstanding_principal) FILTER (WHERE s.days_past_due > 30), 0)
           / SUM(s.outstanding_principal)                                       AS par30
FROM fact_portfolio_snapshot s
JOIN dim_officer o   ON o.officer_key = s.officer_key
JOIN dim_officer cur ON cur.officer_id = o.officer_id AND cur.is_current
WHERE s.month_end = (SELECT m FROM latest) AND NOT s.is_written_off
GROUP BY o.officer_id, o.officer_name, cur.branch_code, o.hire_date
ORDER BY par30 DESC;

-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_product_risk AS
WITH latest AS (SELECT MAX(month_end) AS m FROM fact_portfolio_snapshot)
SELECT p.product_code, p.product_name,
       COUNT(*)                                                                 AS active_loans,
       SUM(s.outstanding_principal)                                             AS portfolio,
       COALESCE(SUM(s.outstanding_principal) FILTER (WHERE s.days_past_due > 30), 0)
           / SUM(s.outstanding_principal)                                       AS par30
FROM fact_portfolio_snapshot s
JOIN dim_product p USING (product_key)
WHERE s.month_end = (SELECT m FROM latest) AND NOT s.is_written_off
GROUP BY ALL
ORDER BY portfolio DESC;

-- ---------------------------------------------------------------------
-- Vintage analysis: share of loans that have EVER been 30+ days late,
-- by half-year disbursement cohort and months on book. Only months on
-- book observable for every loan of the cohort are reported, and only
-- cohorts whose whole life is inside the snapshot window (no left-censoring).
CREATE OR REPLACE VIEW vw_vintage_ever30 AS
WITH first30 AS (
    SELECT loan_id, MIN(months_on_book) FILTER (WHERE days_past_due > 30) AS mob_first30
    FROM fact_portfolio_snapshot GROUP BY loan_id
),
loans AS (
    SELECT f.loan_id, f.disbursement_date,
           year(f.disbursement_date) || '-H' || CASE WHEN month(f.disbursement_date) <= 6 THEN 1 ELSE 2 END AS cohort,
           x.mob_first30
    FROM fact_disbursement f LEFT JOIN first30 x USING (loan_id)
    WHERE f.disbursement_date >= DATE '2023-01-01'   -- older loans were not observed from month 1
),
cohorts AS (
    SELECT cohort, MAX(disbursement_date) AS last_disbursed, COUNT(*) AS cohort_loans FROM loans GROUP BY cohort
),
mob AS (SELECT CAST(range AS INTEGER) AS mob FROM range(1, 25))
SELECT l.cohort, m.mob, c.cohort_loans,
       AVG(CASE WHEN l.mob_first30 <= m.mob THEN 1.0 ELSE 0.0 END) AS ever30_rate
FROM loans l
JOIN cohorts c USING (cohort)
JOIN mob m ON date_diff('month', c.last_disbursed, DATE '2025-12-31') >= m.mob
GROUP BY l.cohort, m.mob, c.cohort_loans
ORDER BY l.cohort, m.mob;

-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_channel_mix_monthly AS
SELECT last_day(payment_date) AS month_end, channel,
       SUM(amount) AS amount,
       SUM(amount) / SUM(SUM(amount)) OVER (PARTITION BY last_day(payment_date)) AS share
FROM fact_repayment
GROUP BY 1, 2
ORDER BY 1, 2;
