-- Step 9: the two tables of the dataset `customer360`, in BigQuery SQL.
--
-- The same columns and types are in data/output/bigquery/*.schema.json (written by
-- python -m pipeline.export_bigquery), which is what `bq load` and the console upload use.
-- Run this file only if you want empty tables first; the upload creates them anyway.

CREATE SCHEMA IF NOT EXISTS customer360
  OPTIONS (description = 'Customer 360: one row and one ID per customer across ERP, POS and LINE OA');

CREATE TABLE IF NOT EXISTS customer360.customer_master (
  customer_id     STRING NOT NULL OPTIONS (description = 'Shared customer ID, C000001 ... ordered by first record date'),
  name            STRING          OPTIONS (description = 'Best name: ERP > POS > LINE, nicknames last'),
  name_source     STRING          OPTIONS (description = 'System the name came from: ERP, POS or LINE'),
  name_is_common  BOOL            OPTIONS (description = 'True if the only name is a nickname such as Boss: do not use in letters'),
  phone           STRING          OPTIONS (description = 'Most recent phone, 10 digits starting with 0'),
  tax_id          STRING          OPTIONS (description = '13-digit tax ID from the ERP'),
  province        STRING          OPTIONS (description = 'Province most records agree on (official Thai name)'),
  in_erp          BOOL   NOT NULL OPTIONS (description = 'Has at least one ERP credit account'),
  in_pos          BOOL   NOT NULL OPTIONS (description = 'Is a POS member at a branch'),
  in_line         BOOL   NOT NULL OPTIONS (description = 'Follows the LINE Official Account'),
  channels        INT64  NOT NULL OPTIONS (description = 'Number of systems the customer appears in (1-3)'),
  records         INT64  NOT NULL OPTIONS (description = 'Number of source records behind this customer'),
  first_seen      DATE   NOT NULL OPTIONS (description = 'Earliest record date in any system'),
  last_seen       DATE   NOT NULL OPTIONS (description = 'Latest record date in any system'),
  review_pending  BOOL   NOT NULL OPTIONS (description = 'A possible match is waiting in the review queue')
)
OPTIONS (description = 'One row per customer (golden record, Step 6)');

CREATE TABLE IF NOT EXISTS customer360.customer_xref (
  source       STRING NOT NULL OPTIONS (description = 'Source system: ERP, POS or LINE'),
  source_id    STRING NOT NULL OPTIONS (description = 'ERP code, POS member ID or LINE user ID'),
  customer_id  STRING NOT NULL OPTIONS (description = 'Shared customer ID (customer_master.customer_id)'),
  name_raw     STRING          OPTIONS (description = 'Name exactly as typed in the source system'),
  record_date  DATE   NOT NULL OPTIONS (description = 'When the record was created in the source system')
)
OPTIONS (description = 'Every source record and the customer it belongs to (Step 6)');
