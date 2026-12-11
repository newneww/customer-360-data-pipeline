# Step 6: Golden record

## Business question

For each customer, what is the one best row, with one customer ID that every system can use?

## Plan

1. Turn each customer from Step 5 into **one row** with **one ID**.
2. When a customer's records disagree, decide which value wins with a **written rule per field**
   (survivorship), based on which system is most trustworthy for that field.
3. Keep a **cross-reference** from every ERP code, POS member ID and LINE user ID to the new ID, so
   each system can use it without changing its own keys.
4. Check that nothing was lost or duplicated on the way.

## What I did

| File | Purpose |
|---|---|
| [`pipeline/golden.py`](../pipeline/golden.py) | Survivorship rules and customer IDs |
| [`tests/test_golden.py`](../tests/test_golden.py) | 10 tests, one per rule |
| [`notebooks/04_golden.ipynb`](../notebooks/04_golden.ipynb) | One customer before and after, what the business gains, quality checks |
| `data/output/customer_master.csv` | One row per customer, rebuilt with `python -m pipeline.golden` |
| `data/output/customer_xref.csv` | Every source record → its `customer_id` |

| Field | Rule | Why |
|---|---|---|
| `name` | ERP, then POS, then LINE; most recent within a system; never a nickname if a better name exists | ERP holds the registered company name; POS often has the owner's personal name; LINE names are chosen by the customer |
| `tax_id` | From the ERP | The only system that has one |
| `phone` | From the most recent record with a phone | People change numbers; the latest is the most likely to answer |
| `province` | The value most records agree on; a tie goes to the most recent | One typo should not move a customer |
| `customer_id` | `C000001`, … in order of the customer's first record | Same input, same IDs |

The master also records where each customer was found (`in_erp`, `in_pos`, `in_line`), first and
last seen dates, whether the name is only a nickname (`name_is_common`), and whether a match is still
waiting in the review queue (`review_pending`).

## Findings

| | Customers | Share |
|---|---|---|
| Total | 3,470 | 100% |
| Found in 2 or more systems | 1,333 | 38% |
| Found in all 3 systems | 255 | 7% |
| Credit customers (ERP) who also walk in (POS) | 936 | 27% |
| With a phone number | 2,592 | 75% |
| Only a nickname as name | 489 | 14% |
| A match still waiting for review | 127 | 4% |

- **One example says it all.** One hardware store had four records: two ERP accounts (opened twice,
  in 2019 and 2023), a POS membership under the owner's personal name, and a LINE follow under the
  shop name. It is now one row, with the registered name and tax ID from the ERP.
- **Sales can see the whole relationship.** 936 walk-in members at the counter are already credit
  customers.
- **The CRM team gains contacts.** 47 LINE followers who left no phone on LINE can now be called,
  because their customer has a phone from another system.
- **Nickname-only customers are visible.** 489 customers have only a nickname, almost all LINE
  followers who matched nothing. Kept and flagged, so no letter is addressed to "Boss".
- **All quality checks pass:** every one of the 5,233 records maps to exactly one customer, IDs are
  unique, record counts add up, and no customer holds two tax IDs.
- **A test caught a wrong assumption of mine, not a bug.** My first test expected a LINE record with
  the same phone but a different province to merge. The Step 5 rules correctly send that pair to
  review instead. The test was fixed, and kept, to protect that behaviour.

## Decisions and trade-offs

- Name priority **ERP > POS > LINE** (decision log #21): the registered name is the one sales and
  finance recognise.
- Phone from the **most recent** record (#22).
- Province by **majority**, ties to the most recent (#23).
- IDs numbered by **first record date** (#24). Deterministic, but they would shift if old data were
  added later. A production system would store IDs once issued and only add new ones.
- Nickname-only customers are **kept and flagged**, not dropped (#25).

## Next step

Step 7: measure, with the answer key, how accurate the matching and the customer count are, and look
closely at the mistakes.
