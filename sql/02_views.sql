-- Step 9: views that answer the business questions, on top of the two tables.
--
-- Written in plain SQL (CASE, COUNT, SUM, GROUP BY; no BigQuery-only functions) so that
-- tests/test_sql.py can run these exact views in SQLite and check every number.
-- In BigQuery: paste the whole file into the query editor and press Run.

-- One row per customer, with the channel combination spelled out.
CREATE OR REPLACE VIEW customer360.dim_customer AS
SELECT
  customer_id,
  name,
  name_is_common,
  phone,
  tax_id,
  province,
  in_erp,
  in_pos,
  in_line,
  channels,
  CASE
    WHEN in_erp AND in_pos AND in_line THEN 'ERP + POS + LINE'
    WHEN in_erp AND in_pos THEN 'ERP + POS'
    WHEN in_erp AND in_line THEN 'ERP + LINE'
    WHEN in_pos AND in_line THEN 'POS + LINE'
    WHEN in_erp THEN 'ERP only'
    WHEN in_pos THEN 'POS only'
    ELSE 'LINE only'
  END AS channel_mix,
  records,
  first_seen,
  last_seen,
  review_pending
FROM customer360.customer_master;

-- Sales: how many customers use each combination of channels?
CREATE OR REPLACE VIEW customer360.customer_channel_summary AS
SELECT
  channel_mix,
  channels,
  COUNT(*) AS customers
FROM customer360.dim_customer
GROUP BY channel_mix, channels;

-- CRM: customers who can be called today (a phone, and no match waiting for review).
CREATE OR REPLACE VIEW customer360.crm_contacts AS
SELECT
  customer_id,
  name,
  name_is_common,
  phone,
  province,
  channel_mix
FROM customer360.dim_customer
WHERE phone IS NOT NULL
  AND NOT review_pending;

-- Credit control: customers with two or more ERP credit accounts.
CREATE OR REPLACE VIEW customer360.duplicate_erp_accounts AS
SELECT
  m.customer_id,
  m.name,
  m.tax_id,
  COUNT(*) AS erp_accounts
FROM customer360.customer_xref AS x
JOIN customer360.customer_master AS m
  ON m.customer_id = x.customer_id
WHERE x.source = 'ERP'
GROUP BY m.customer_id, m.name, m.tax_id
HAVING COUNT(*) >= 2;

-- Management: customers per province, and the share that buys in more than one channel.
CREATE OR REPLACE VIEW customer360.province_summary AS
SELECT
  COALESCE(province, '(unknown)') AS province,
  COUNT(*) AS customers,
  SUM(CASE WHEN channels >= 2 THEN 1 ELSE 0 END) AS multi_channel_customers,
  ROUND(AVG(CASE WHEN channels >= 2 THEN 1.0 ELSE 0.0 END), 3) AS multi_channel_share
FROM customer360.customer_master
GROUP BY COALESCE(province, '(unknown)');
