# Step 9: BigQuery

## Business question

How can analysts and other teams use the customer master every day with plain SQL, without
Python and without this repository?

## Plan

1. Export the two tables (customer master and cross-reference) in a form **Google BigQuery** loads
   without surprises: declared types, no lost leading zeros, no stray characters.
2. Put the business answers from Step 8 into **views**, so that "how many multi-channel customers?"
   is one `SELECT` for anyone.
3. Test the views on every push, even though CI has no BigQuery.
4. Load it two ways: the BigQuery console (free BigQuery Sandbox, no credit card) or one script.

## What I did

| File | Purpose |
|---|---|
| [`pipeline/export_bigquery.py`](../pipeline/export_bigquery.py) | Writes `data/output/bigquery/`: two CSVs and their schema files. Last step of `python -m pipeline.run` |
| [`sql/01_tables.sql`](../sql/01_tables.sql) | The dataset `customer360` and its two tables, with a description for every column |
| [`sql/02_views.sql`](../sql/02_views.sql) | Five views for the business (below) |
| [`sql/03_example_queries.sql`](../sql/03_example_queries.sql) | Five questions an analyst can answer with them |
| [`sql/load_bigquery.sh`](../sql/load_bigquery.sh) | Loads everything with the `bq` command-line tool: `bash sql/load_bigquery.sh <project-id>` |
| [`tests/test_sql.py`](../tests/test_sql.py) | Runs the real views in SQLite on the real data and checks every number against Python |

**The data model**

```
customer_xref (5,233 rows)               customer_master (3,470 rows)
  source, source_id  ─── customer_id ───►  customer_id, name, phone, tax_id, province,
  name_raw, record_date                    in_erp, in_pos, in_line, channels, ...
```

| View | Who it is for | Answers |
|---|---|---|
| `dim_customer` | Everyone | One row per customer, with `channel_mix` spelled out ("ERP + POS") |
| `customer_channel_summary` | Sales | Customers per channel combination |
| `crm_contacts` | CRM | Customers with a phone and nothing waiting for review |
| `duplicate_erp_accounts` | Credit control | Customers with two or more ERP accounts |
| `province_summary` | Management | Customers and multi-channel share per province |

## Findings

The numbers the views return, checked by `tests/test_sql.py` on every push:

| Channel combination | Customers |
|---|---|
| POS only | 902 |
| LINE only | 848 |
| ERP + POS | 681 |
| ERP only | 387 |
| POS + LINE | 275 |
| ERP + POS + LINE | 255 |
| ERP + LINE | 122 |
| **Total** | **3,470** |

- `crm_contacts` returns **2,529** customers and `duplicate_erp_accounts` returns **46**, the same as
  the Python answers in [Step 8](07_results.md). SQL and Python agree.
- **Multi-channel share is similar everywhere** (about 41-46% in the top provinces: นครราชสีมา 45.7%,
  ปทุมธานี 45.0%, ขอนแก่น 44.6%). No province stands out, so a cross-channel campaign need not be
  regional.
- **What was tested, and what was not.** The SQL logic was run on the real data in SQLite, and the
  export format (no BOM, `true`/`false`, phones as text) is tested. The tables were then **loaded
  into a real BigQuery Sandbox project through the console**, and the views returned the same numbers
  as SQLite (3,470 and 5,233 rows; channel mix 902 / 848 / 681 / 387 / 275 / 255 / 122). That load
  found one bug: the console's schema box rejects `BOOL`/`INT64`, so the schema files now say
  `BOOLEAN`/`INTEGER` (decision #37). The `bq` script `sql/load_bigquery.sh` has still not been run.
  The console steps are in the [Thai guide](how_to_run_th.md), Step 9.

## Decisions and trade-offs

- **A separate BigQuery export** (decision log #33) instead of loading the Step 6 CSVs directly:
  those have a byte-order mark and `True`/`False`, which BigQuery reads badly.
- **Phone and tax ID are STRING** (#34). As numbers, `0816637876` would become `816637876`.
- **Views in plain SQL** (#35), no BigQuery-only functions, so CI can run them in SQLite. The cost:
  no BigQuery-specific features such as `COUNTIF` or partitioning, which this data size does not need.
- **Console upload or a script with the user's own login** (#36), not a service-account key in the
  repository: no secret ever lives in the code.

## Next step

The plan is complete. Ideas beyond it: schedule the pipeline to refresh BigQuery nightly, store
customer IDs once issued so they never change, and build a small review screen for the 94 pairs in
the review queue.
