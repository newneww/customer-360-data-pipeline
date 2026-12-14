# Customer 360 Data Pipeline

**One customer, three systems, three spellings.** This project turns customer records scattered
across an ERP, a point-of-sale system and a LINE Official Account into **one customer master with
one customer ID**, and measures how accurate that matching is.

> Status: **all 9 steps done**: the pipeline runs with one command, the business questions are answered
> ([results](docs/07_results.md)), and the customer master is ready for [BigQuery](docs/08_bigquery.md). Built one step at a time; each step is written
> up before and after the work.

## How to read this repo

| If you have… | Read |
|---|---|
| 2 minutes | This page, then the [results](docs/07_results.md): the answers for each team |
| 10 minutes | [Problem and plan](docs/00_problem_and_plan.md): the business case, success metrics, risks and plan |
| More | Each step's write-up in [`docs/`](docs/) and the [decision log](docs/decision_log.md) |

Every step write-up follows the same structure: **business question → plan → what I did →
findings → decisions → next step**.

## The problem in brief

*BuildMart Supply* is a **fictional** building-materials distributor in Thailand. The same
customer appears in the ERP (credit accounts), the POS (walk-in members at 8 branches) and LINE OA
(self-registered followers), with no shared ID. The company cannot say how many customers it really
has, or which ones buy in more than one channel.

## How success is measured

| Metric | Target |
|---|---|
| Precision of matches (wrong merges are expensive) | ≥ 0.98 |
| Recall of matches | ≥ 0.90 |
| Estimated real customers vs. truth | within ±2% |
| Review queue for a person | ≤ 200 pairs |

Why these targets: see [Problem and plan, section 4](docs/00_problem_and_plan.md#4-how-we-will-know-it-worked-success-metrics).

## Plan and progress

| # | Step | Deliverable | Status |
|---|---|---|---|
| 1 | Problem and plan | [docs/00_problem_and_plan.md](docs/00_problem_and_plan.md) | ✅ done |
| 2 | Data design | [docs/01_data_design.md](docs/01_data_design.md): 5,233 records in 3 systems, 2,774 real customers | ✅ done |
| 3 | Explore | [docs/02_explore.md](docs/02_explore.md), [notebook](notebooks/01_explore.ipynb): 10 issues ranked; phone in 6 formats, half of LINE has no phone | ✅ done |
| 4 | Clean | [docs/03_clean.md](docs/03_clean.md), [code](pipeline/clean.py), [notebook](notebooks/02_clean.ipynb): every value standardised, none lost; 53 tests | ✅ done |
| 5 | Match | [docs/04_link.md](docs/04_link.md), [code](pipeline/link.py), [notebook](notebooks/03_link.ipynb): 3,470 customers (upper bound), 94 pairs for review | ✅ done |
| 6 | Golden record | [docs/05_golden.md](docs/05_golden.md), [code](pipeline/golden.py), [notebook](notebooks/04_golden.ipynb): one ID per customer; 38% buy in 2+ channels | ✅ done |
| 7 | Evaluate | [docs/06_evaluate.md](docs/06_evaluate.md), [code](pipeline/evaluate.py), [notebook](notebooks/05_evaluate.ipynb): precision 0.998 ✅, recall 0.678 ❌ (data allows at most 0.703); est. 2,888 customers | ✅ done |
| 8 | Results | [docs/07_results.md](docs/07_results.md), [one command](pipeline/run.py), [CI](.github/workflows/ci.yml): about 2,888 customers, 38% in 2+ channels, 2,529 ready to call | ✅ done |
| 9 | BigQuery | [docs/08_bigquery.md](docs/08_bigquery.md), [SQL](sql/), [export](pipeline/export_bigquery.py): 2 tables, 5 business views, tested in CI | ✅ done |

## The data

All data is **synthetic** and the company is **fictional**; no real person's data is used.

| File | Rows |
|---|---|
| [`data/raw/erp_customers.csv`](data/raw/erp_customers.csv) | 1,491 |
| [`data/raw/pos_members.csv`](data/raw/pos_members.csv) | 2,242 |
| [`data/raw/line_contacts.csv`](data/raw/line_contacts.csv) | 1,500 |
| **Real customers behind them** | **2,774** |

`data/truth/` is the answer key, used only to measure accuracy. How and why the data was made
messy: [data design](docs/01_data_design.md).

## Run it

**Step-by-step guide in Thai, with expected output for every command:**
[วิธีรันเองทีละ step](docs/how_to_run_th.md)

Open in the browser with **Code → Codespaces → Create codespace on main** (Python and the
requirements install themselves), or locally:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python data/generate.py          # recreates data/raw and data/truth (identical files)
```

Run the whole pipeline and the tests:

```bash
python -m pipeline.run           # Steps 4-9 in order; writes data/clean/ and data/output/ (~30 s)
pytest                           # all tests
```

Each step can also be run on its own: `python -m pipeline.clean`, `pipeline.link`,
`pipeline.golden`, `pipeline.evaluate`, `pipeline.results`, `pipeline.export_bigquery`. Every push runs the same commands in
[CI](.github/workflows/ci.yml), which also checks that two runs give identical files.

Load into Google BigQuery (optional, needs a Google Cloud project; the free BigQuery Sandbox works):

```bash
bash sql/load_bigquery.sh <your-project-id>   # or upload in the console: see the Thai guide, Step 9
```

## Stack

Python (pandas, RapidFuzz) · pytest · Jupyter · SQL · Google BigQuery
