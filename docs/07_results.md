# Step 8: Results

## Business question

Step 1 asked: *Who are our customers, really, and which of them buy from us in more than one
channel?* This page gives the answers, team by team, with what each number can and cannot be used for.

## Plan

1. Make the whole pipeline run with **one command**, giving the same result every run: the last
   Step 1 target.
2. Check that promise **automatically on every push** (continuous integration), together with all tests.
3. Turn the customer master into answers each team from Step 1 can act on, plus a contact list
   the CRM team can use today.
4. State the limits honestly, and what to do next.

## What I did

| File | Purpose |
|---|---|
| [`pipeline/run.py`](../pipeline/run.py) | `python -m pipeline.run`: clean → match → golden record → evaluate → business answers |
| [`pipeline/results.py`](../pipeline/results.py) | Answers per team and the CRM contact list. Does **not** use the answer key |
| [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) | On every push: regenerate the data and check it is identical, run the pipeline twice and compare checksums, run all tests |
| [`tests/test_results.py`](../tests/test_results.py) | The contact list keeps only customers who can be called and are not waiting for review |
| `data/output/business_answers.csv` | The table below |
| `data/output/crm_contact_list.csv` | 2,529 customers, one phone each |

## Findings

### Answers for each team

| Team | Question | Answer | What it means |
|---|---|---|---|
| Management | How many customers do we have? | **about 2,888** (between 2,724 and 3,470) | Not 5,233: that is the sum of three systems that count the same customer up to 3 times |
| Sales | Which customers buy in more than one channel? | **1,333 (38%)** | Found in 2 or more systems |
| Sales | Which credit customers also walk in at a branch? | **936** | Call them as one account |
| Sales | Which customers use all three channels? | **255** | The most engaged customers |
| CRM | How many customers can we call? | **2,592** | One phone per customer: no shop gets the same campaign three times |
| CRM | LINE followers who left no phone, now reachable by phone | **47** | Their phone came from the ERP or the POS |
| CRM | Customers known only by a nickname | **489** | Flagged: do not use this name in a letter |
| Credit control | Customers with two or more ERP accounts | **46** | Duplicate credit accounts: check before approving more credit |
| Data team | Matches waiting for a person to check | **127 customers** (94 pairs) | About one working day |

(The true number of customers, known only because the data is synthetic, is 2,774: the estimate is
4.1% high, and the range contains it.)

### Every target from Step 1

| Target | Result | Met? | Where |
|---|---|---|---|
| Precision ≥ 0.98 | 0.998 | ✅ | [Step 7](06_evaluate.md) |
| Recall ≥ 0.90 | 0.678; this data allows at most 0.703 | ❌ | [Step 7](06_evaluate.md) |
| Customer count within ±2% | estimate 2,888 (+4.1%) | ❌ (close) | [Step 7](06_evaluate.md) |
| Review queue ≤ 200 pairs | 94 | ✅ | [Step 5](04_link.md) |
| One command, same result every run | `python -m pipeline.run`, checked by CI | ✅ | this page |

### Limits: what these numbers cannot be used for

- **The data is synthetic.** The rules are written in business terms and should carry over, but the
  numbers are about a fictional company.
- **Recall is limited by missing phone numbers, not by the rules.** 91% of missed matches have no
  phone and only a nickname. Customer counts are therefore an estimate with a range.
- **Customer IDs are numbered by first record date.** Adding older data would shift them. A
  production system would store IDs once issued and only add new ones.
- **Some customers are not final.** 127 customers are touched by a pair waiting for review; they are
  left out of the CRM contact list until a person decides.

## Decisions and trade-offs

- **`run.py` simply calls each step's own `main()`** (decision log #30). Each step can still be run
  and read on its own; the price is that matching is computed more than once (the whole run takes
  about 20 seconds).
- **Reproducibility is checked by machine, not by promise** (#31): CI runs the pipeline twice and
  compares checksums of every output file.
- **The CRM contact list leaves out customers waiting for review** (#32): better to call 2,529 settled
  customers than to call one shop under another shop's name.

## What to do next

| Action | Who | Why |
|---|---|---|
| Ask for a phone number when a customer follows the LINE OA | Marketing | 624 of the 746 records with no evidence come from LINE: the biggest gain, and no code can replace it |
| Work through the review queue (94 pairs) | Data team, one day | 74 are real matches; recall rises to its ceiling of 0.703 |
| Store customer IDs once issued | Data team | So that IDs never change when data is added |
| Load the master into BigQuery with ready-made views | Data team | So analysts can use it without Python (Step 9, optional) |

## Next step

Step 9 (optional): tables and views in Google BigQuery. It needs a Google Cloud project.
