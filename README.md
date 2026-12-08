# Customer 360 Data Pipeline

**One customer, three systems, three spellings.** This project turns customer records scattered
across an ERP, a point-of-sale system and a LINE Official Account into **one customer master with
one customer ID**, and measures how accurate that matching is.

> Status: **Step 1 of 9 done** (problem and plan). Built one step at a time; each step is written
> up before and after the work.

## How to read this repo

| If you have… | Read |
|---|---|
| 2 minutes | This page |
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
| 2 | Data design | Synthetic data generator and its rationale | ⏳ next |
| 3 | Explore | Ranked list of data-quality issues | |
| 4 | Clean | Standardised names, phones, tax IDs, provinces + tests | |
| 5 | Match | Blocking, fuzzy scoring, thresholds, review queue | |
| 6 | Golden record | One row and one ID per customer | |
| 7 | Evaluate | Precision / recall vs. truth, error analysis, quality tests | |
| 8 | Results | One-command pipeline, CI, answers for the business | |
| 9 | BigQuery (optional) | SQL tables and views | |

## Stack

Python (pandas, RapidFuzz) · pytest · Jupyter · SQL · Google BigQuery
