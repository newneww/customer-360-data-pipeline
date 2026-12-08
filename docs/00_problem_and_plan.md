# Step 1: Problem and plan

> Written **before** any code. This page is the brief I would hand to a manager to agree on
> what we are solving, how we will know it worked, and in what order the work will happen.

## 1. Business question

*BuildMart Supply* is a **fictional** building-materials distributor in Thailand. It sells to
hardware stores, contractors and homeowners through three systems that were bought at different
times and never connected:

| System | Who is in it | Who types the data |
|---|---|---|
| **ERP** | B2B credit accounts (company name, tax ID, phone, province) | Credit clerks at head office |
| **POS** | Walk-in members registered at 8 branches | Counter staff, often in a hurry |
| **LINE OA** | People who followed the company's LINE Official Account | The customers themselves |

There is **no shared customer ID**. The same hardware store can appear as
`บจก.สินมั่นคงก่อสร้าง` in the ERP, `สินมั่นคง ก่อสร้าง (สาขา 2)` at a branch, and
`ร้านสินมั่นคง` on LINE, each with a different phone format.

**The question:** *Who are our customers, really — and which of them buy from us in more than one
channel?*

## 2. Who needs the answer, and what it costs today

| Team | Today | With one customer master |
|---|---|---|
| CRM / marketing | Cannot count customers; the same shop gets the same LINE campaign three times | One contact list, no duplicates, campaigns targeted by channel |
| Sales | Cannot see that a POS walk-in is already a large credit customer | Sees the whole relationship before calling |
| Management | Reports "5,233 customers" (sum of three systems) | Knows the true number and the cross-channel share |
| Credit control | Risk of opening a second credit line for an existing debtor | Duplicates flagged before approval |

## 3. What the project delivers

One **customer master table**: one row and one `customer_id` per real customer, plus a lookup
table that says which ERP / POS / LINE record belongs to which `customer_id`, and a short
**review queue** of uncertain matches for a person to check.

## 4. How we will know it worked (success metrics)

The data is synthetic, so we know the right answer and can measure accuracy honestly
(see the data design write-up in Step 2).

| Metric | Target | Why this target |
|---|---|---|
| **Precision** of matched pairs | ≥ 0.98 | A wrong merge mixes two customers' credit, purchases and personal data. This is the expensive mistake. |
| **Recall** of matched pairs | ≥ 0.90 | A missed match only leaves a duplicate, which is the situation today. Cheaper, so a lower bar. |
| Estimated number of real customers | within ±2% of the truth (2,774) | The number management will quote. |
| Review queue size | ≤ 200 pairs | About one working day for one person. |
| Reproducibility | one command, same result every run | Anyone can re-run and check the work. |

## 5. Scope and assumptions

**In scope:** cleaning names, phones, tax IDs and provinces; matching records within and across the
three systems; building the customer master; measuring accuracy; loading to BigQuery (optional).

**Out of scope:** sales transactions, addresses, real-time matching, a user interface for the review
queue.

**Assumptions**
- A phone number or tax ID shared by two records is strong, but not perfect, evidence of the same
  customer (families and shops share phones).
- Names alone are weak evidence: Thai shop names repeat a small set of words (`เจริญ`, `ทรัพย์`,
  `ก่อสร้าง`).
- The truth file is used **only to measure**, never as an input to matching.

## 6. Risks

| Risk | Impact | How the plan handles it |
|---|---|---|
| False merges | Wrong credit or contact data, PDPA exposure | Precision target set higher than recall; uncertain pairs go to a person |
| Chains (A≈B, B≈C, so A=C) merge unrelated customers | One "customer" swallows many | Check cluster sizes; cap or split large clusters |
| Over-fitting to synthetic data | Rules that only work on this data | Rules explained in business terms; error analysis in Step 7 |
| Personal data in a public repo | Privacy | All data synthetic and fictional |

## 7. The plan

Each step ends with a short write-up in `docs/` using the same headings: business question, plan,
what I did, findings, decisions, next step.

| # | Step | Question it answers | Deliverable |
|---|---|---|---|
| 1 | Problem and plan | What are we solving and how will we know? | This page |
| 2 | Data design | What data do we have, and why does it look like this? | `data/generate.py`, `docs/01_data_design.md` |
| 3 | Explore | How messy is it, exactly? | Notebook + ranked list of data-quality issues |
| 4 | Clean | Can every system's records be put in one format? | `pipeline/clean.py` + tests, before/after table |
| 5 | Match | Which records are the same customer? | `pipeline/link.py`, thresholds, review queue |
| 6 | Golden record | What is the one best row per customer? | `pipeline/golden.py`, customer master |
| 7 | Evaluate | How accurate is it, and where does it fail? | Precision / recall, error analysis, quality tests |
| 8 | Results | What do we tell the business? | One-command pipeline, CI, results page |
| 9 | BigQuery (optional) | How would analysts use it? | SQL tables and views |

Decisions made along the way are recorded in the [decision log](decision_log.md).

## Next step

Step 2: bring in the synthetic data and explain how it was designed.
