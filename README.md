# Customer 360 Data Pipeline

One customer, three systems, three spellings. This project builds the pipeline that turns
customer records scattered across an ERP, a point-of-sale system and a LINE Official Account
into **one customer master with one customer ID**, and measures how accurate that matching is.

**Stack:** Python (pandas, NumPy, RapidFuzz) · pytest · SQL · Google BigQuery

> Status: in progress. See the plan below.

## The business

*BuildMart Supply* is a **fictional** building-materials distributor in Thailand selling to
hardware stores, contractors and homeowners. The same customer shows up in:

| System | What it holds | Typed by |
|---|---|---|
| ERP | B2B credit accounts: company name, tax ID, phone, province | Credit clerks |
| POS | Walk-in members registered at 8 branches | Counter staff |
| LINE OA | People who followed the company's LINE account | The customers themselves |

Because nobody links these records, the company cannot answer basic questions: how many
customers do we really have, which ones buy in more than one channel, and who should the
CRM team contact.

## The data

All data is **synthetic**, produced by [`data/generate.py`](data/generate.py) with a fixed seed,
and deliberately messy in the ways real customer data is:

- company prefixes and suffixes (`บจก.`, `หจก.`, `บริษัท … จำกัด`, `(สาขา 2)`), typos and stray spaces
- phone numbers in six formats (`081-234-5678`, `+66 81 234 5678`, `812345678`, …)
- province names spelled up to five ways (`กทม`, `กทม.`, `กรุงเทพฯ`, `Bangkok`, …)
- missing values, and the same customer registered twice in one system

| File | Rows |
|---|---|
| `data/raw/erp_customers.csv` | 1,491 |
| `data/raw/pos_members.csv` | 2,242 |
| `data/raw/line_contacts.csv` | 1,500 |
| **Real customers behind them** | **2,774** |

`data/truth/` records which source row belongs to which real customer. A real company never
has this file; here it is used **only to evaluate** the matching (precision / recall), never
to do it.

Open it in the browser with **Code → Codespaces → Create codespace on main**: Python 3.12 and
the requirements install themselves. Or locally:

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python data/generate.py
```

Run the pipeline and the tests:

```bash
python -m pipeline.clean      # Step 2: writes data/clean/customers_clean.csv
pytest
```

## Plan

| # | Step | Status |
|---|---|---|
| 1 | Generate the data and explore it with pandas (profiling, missing values, format variants) | done: [notebook](notebooks/01_explore.ipynb) |
| 2 | Cleansing and standardisation: Thai names, phone numbers, tax IDs, provinces | done: [notebook](notebooks/02_clean.ipynb), [code](pipeline/clean.py) |
| 3 | Record linkage: blocking, fuzzy matching (RapidFuzz), scoring and thresholds, review queue | |
| 4 | Golden record and survivorship rules: one row and one ID per customer | |
| 5 | Automated data-quality tests (pytest) and precision / recall against the truth file | |
| 6 | Load to BigQuery and build SQL views | |
