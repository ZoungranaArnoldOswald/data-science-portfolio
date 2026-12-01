-- =====================================================================
-- 00 STAGING
-- Land the nightly core-banking export as typed staging tables.
-- {source} is replaced by the loader with the path of data/source.
-- Staging keeps source column names; no business logic lives here.
-- =====================================================================

CREATE OR REPLACE TABLE stg_branches AS
SELECT CAST(branch_code AS VARCHAR) AS branch_code, branch_name, city, region, zone,
       CAST(opened_date AS DATE) AS opened_date
FROM read_csv_auto('{source}/branches.csv', header = true);

CREATE OR REPLACE TABLE stg_products AS
SELECT product_code, product_name, product_type,
       CAST(min_amount AS BIGINT) AS min_amount, CAST(max_amount AS BIGINT) AS max_amount,
       CAST(min_term AS INTEGER) AS min_term, CAST(max_term AS INTEGER) AS max_term,
       CAST(annual_rate AS DECIMAL(6, 4)) AS annual_rate
FROM read_csv_auto('{source}/products.csv', header = true);

CREATE OR REPLACE TABLE stg_officers AS
SELECT officer_id, officer_name, gender, CAST(hire_date AS DATE) AS hire_date
FROM read_csv_auto('{source}/officers.csv', header = true);

CREATE OR REPLACE TABLE stg_officer_assignments AS
SELECT officer_id, branch_code, CAST(valid_from AS DATE) AS valid_from, CAST(valid_to AS DATE) AS valid_to
FROM read_csv('{source}/officer_assignments.csv', header = true,
              columns = {'officer_id': 'VARCHAR', 'branch_code': 'VARCHAR', 'valid_from': 'DATE', 'valid_to': 'DATE'});

CREATE OR REPLACE TABLE stg_clients AS
SELECT client_id, client_name, gender, CAST(age AS INTEGER) AS age, sector, branch_code,
       CAST(onboard_date AS DATE) AS onboard_date
FROM read_csv_auto('{source}/clients.csv', header = true);

CREATE OR REPLACE TABLE stg_loans AS
SELECT loan_id, client_id, product_code, branch_code, officer_id,
       CAST(disbursement_date AS DATE) AS disbursement_date,
       CAST(principal AS BIGINT) AS principal, CAST(term_months AS INTEGER) AS term_months,
       CAST(annual_rate AS DECIMAL(6, 4)) AS annual_rate, CAST(loan_cycle AS INTEGER) AS loan_cycle
FROM read_csv_auto('{source}/loans.csv', header = true);

CREATE OR REPLACE TABLE stg_repayment_schedule AS
SELECT loan_id, CAST(installment_no AS INTEGER) AS installment_no, CAST(due_date AS DATE) AS due_date,
       CAST(principal_due AS BIGINT) AS principal_due, CAST(interest_due AS BIGINT) AS interest_due
FROM read_csv_auto('{source}/repayment_schedule.csv', header = true);

CREATE OR REPLACE TABLE stg_repayments AS
SELECT payment_id, loan_id, CAST(installment_no AS INTEGER) AS installment_no,
       CAST(payment_date AS DATE) AS payment_date, CAST(amount AS BIGINT) AS amount, channel
FROM read_csv_auto('{source}/repayments.csv', header = true);
