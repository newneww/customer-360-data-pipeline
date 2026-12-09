# Step 5: Match records into customers

## Business question

Which records, across and inside the three systems, belong to the same customer?

## Plan

1. **Compare only pairs that could match** (blocking). Comparing all 5,233 records with each other
   means 13.7 million pairs, almost all obviously different.
2. **Decide each pair with readable rules**, not a black-box score, so a manager can see why two
   records were joined.
3. **Use a name only when the data shows it identifies one person.** Step 3 showed names are the
   weakest evidence.
4. **Send the grey zone to a person**: a review queue of at most 200 pairs (the Step 1 target).
5. Join matched pairs into customers, **guarding against chains** that would merge unrelated customers.
6. Do not use the answer key. Accuracy is measured in Step 7.

## What I did

| File | Purpose |
|---|---|
| [`pipeline/link.py`](../pipeline/link.py) | Blocking, rules, clustering with the chain guard |
| [`tests/test_link.py`](../tests/test_link.py) | 11 tests, one per rule, including the chain case |
| [`notebooks/03_link.ipynb`](../notebooks/03_link.ipynb) | What the rules decided on the real data, with examples |
| `data/output/` | `candidate_pairs.csv`, `review_queue.csv`, `linked_records.csv`, rebuilt with `python -m pipeline.link` |

**When is a name good enough?** A name is *distinctive*, and usable as evidence, only if Step 4 did
not flag it as common **and** the data never shows it with two different phone numbers. 549 of
1,692 names fail the second test: not only nicknames, but full personal names and shop names
(`ไพศาลรุ่งเรืองก่อสร้าง` appears with 5 different phones).

**The rules**, checked top to bottom:

| Evidence | Decision |
|---|---|
| Same tax ID | **match** (review if provinces differ) |
| Same phone, nothing contradicts | **match** (review if province or tax ID differs) |
| Phones or tax IDs differ | **no match** |
| Same distinctive name, same province | **match** |
| Same distinctive name, province unknown | **review** |
| Very similar distinctive name (one typo), same province | **review** |
| Anything else | **no match** |

## Findings

| | |
|---|---|
| Possible pairs | 13,689,528 |
| Compared after blocking | 6,779 (0.05%) |
| Matches | 2,120 (1,998 on phone, 37 on tax ID, 85 on name) |
| For review | **94 pairs** (156 records), target ≤ 200 |
| Customers found | **3,470** |
| Customers in all three systems | 255 |

- **Phone does most of the work.** 94% of matches come from a shared phone, and most of those
  records have *different names*: the shop in the ERP, the owner's name at the POS, a nickname on LINE.
- **A chain was caught.** Two ERP accounts named `ทรัพย์อุดมก่อสร้าง` in Bangkok have different tax
  IDs: two companies. A LINE contact with the same name matched each of them. Each pair looked fine
  alone, but together they would have merged two companies. The first version of the code did merge
  them; the final version merges strongest evidence first and refuses any merge that would put two
  tax IDs (or, for a name match, two phones) into one customer. 3 merges were refused and sent to review.
- **3,470 is an upper bound.** 746 records, mostly LINE followers, have no phone and only a nickname
  or shared name. Nothing can place them, so each counts as its own customer, although many are
  surely known in another system. Without them the count is 2,724. The true number is likely
  **between about 2,700 and 3,470**; Step 7 measures it against the answer key.
- **Tests caught a crash.** When no records share anything, the first version failed on an empty
  table. Fixed, with a test.

## Decisions and trade-offs

- **Rules instead of a weighted score** (decision log #16). The original plan was a weighted score
  with thresholds chosen on a hand-labelled sample. Rules turned out clearer to explain, and they need
  no labelled data, which this project does not have without using the answer key.
- **A name counts only if the data never shows it with two phones** (#17). Data-driven, so it also
  catches common full names and repeated shop names, not just a list of nicknames.
- **Similar names go to review, never auto-match** (#18). One letter can be a typo or a different shop.
- **Strongest evidence first, conflicting merges refused** (#19). Prevents chains.
- **Records with no usable evidence stay as their own customer** (#20), instead of being guessed into
  another one. This overstates the count but never merges two different customers.

## Next step

Step 6: turn each customer into one golden record, with one customer ID and the best value for each
field.
