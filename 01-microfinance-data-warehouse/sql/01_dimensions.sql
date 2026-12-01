-- =====================================================================
-- 01 DIMENSIONS
-- Conformed dimensions with integer surrogate keys.
-- dim_officer is a Slowly Changing Dimension type 2: one row per
-- (officer, branch assignment), so history is never overwritten.
-- =====================================================================

-- ---------------------------------------------------------------- date
CREATE OR REPLACE TABLE dim_date AS
WITH d AS (
    SELECT CAST(range AS DATE) AS date
    FROM range(DATE '2022-01-01', DATE '2027-01-01', INTERVAL 1 DAY)
)
SELECT
    CAST(strftime(date, '%Y%m%d') AS INTEGER)            AS date_key,
    date,
    year(date)                                           AS year,
    quarter(date)                                        AS quarter,
    year(date) || '-Q' || quarter(date)                  AS year_quarter,
    month(date)                                          AS month,
    strftime(date, '%b')                                 AS month_short,
    strftime(date, '%Y-%m')                              AS year_month,
    dayofweek(date)                                      AS day_of_week,
    date = last_day(date)                                AS is_month_end,
    -- Sahelian agricultural calendar: relevant for crop-loan repayment risk
    CASE WHEN month(date) BETWEEN 6 AND 9 THEN 'Lean season'
         WHEN month(date) BETWEEN 10 AND 12 THEN 'Harvest'
         ELSE 'Dry season' END                           AS agri_season
FROM d;

-- -------------------------------------------------------------- branch
CREATE OR REPLACE TABLE dim_branch AS
SELECT ROW_NUMBER() OVER (ORDER BY branch_code) AS branch_key,
       branch_code, branch_name, city, region, zone, opened_date
FROM stg_branches;

-- ------------------------------------------------------------- product
CREATE OR REPLACE TABLE dim_product AS
SELECT ROW_NUMBER() OVER (ORDER BY product_code) AS product_key,
       product_code, product_name, product_type, min_amount, max_amount, min_term, max_term, annual_rate
FROM stg_products;

-- -------------------------------------------------------------- client
CREATE OR REPLACE TABLE dim_client AS
SELECT ROW_NUMBER() OVER (ORDER BY client_id) AS client_key,
       client_id, gender, age,
       CASE WHEN age < 25 THEN '18-24' WHEN age < 35 THEN '25-34' WHEN age < 45 THEN '35-44'
            WHEN age < 55 THEN '45-54' ELSE '55+' END AS age_band,
       sector, branch_code AS home_branch_code, onboard_date
FROM stg_clients;          -- client names are deliberately not carried into the warehouse (data minimisation)

-- ----------------------------------------------------- officer (SCD 2)
CREATE OR REPLACE TABLE dim_officer AS
SELECT ROW_NUMBER() OVER (ORDER BY a.officer_id, a.valid_from) AS officer_key,
       a.officer_id,
       o.officer_name,
       o.gender,
       o.hire_date,
       a.branch_code,
       a.valid_from,
       COALESCE(a.valid_to, DATE '9999-12-31')         AS valid_to,
       a.valid_to IS NULL                               AS is_current
FROM stg_officer_assignments a
JOIN stg_officers o USING (officer_id);
