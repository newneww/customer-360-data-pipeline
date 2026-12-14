# Step 7: Evaluate

## Business question

Can the CRM team trust these customers? Did we reach the targets set in Step 1, and where we did
not, why not?

## Plan

1. Open the answer key (`data/truth/`) for the **first time** in the project, and only to **grade**.
   A rule tuned on the answer key would look perfect here and fail on real data, where no answer key
   exists (decision log #4).
2. Measure each Step 1 target: pair precision and recall, the customer count, the review queue.
3. For every mistake, find **one cause**, so that we know what would fix it: a rule, a person, or
   better data.
4. Only then decide whether to change any rule.
5. Add quality tests that run on the real output, so a later change cannot silently break it.

## What I did

| File | Purpose |
|---|---|
| [`pipeline/evaluate.py`](../pipeline/evaluate.py) | Metrics, causes of every missed pair, count estimate, review-queue accuracy |
| [`tests/test_quality.py`](../tests/test_quality.py) | 11 tests: the metric by hand, and promises the CRM team relies on |
| [`notebooks/05_evaluate.ipynb`](../notebooks/05_evaluate.ipynb) | The scorecard, the mistakes, the ceiling, the estimate |
| `data/output/evaluation.csv` | The scorecard, rebuilt with `python -m pipeline.evaluate` |
| `data/output/missed_pairs.csv` | Every missed pair with its cause |

**How the pair metrics are counted.** A customer with 3 records gives 3 pairs (A-B, A-C, B-C).
*Precision*: of the pairs we put together, the share that really belong together.
*Recall*: of the pairs that really belong together, the share we put together.

## Findings

### The scorecard

| Metric | Target | Result | Met? |
|---|---|---|---|
| Pair precision | ≥ 0.98 | **0.998** (2,146 of 2,150 pairs right) | ✅ |
| Pair recall | ≥ 0.90 | **0.678** (2,146 of 3,164 true pairs found) | ❌ |
| Customers found | 2,774 ± 2% | 3,470 (+25.1%) | ❌ |
| Customer count estimate, without the answer key | 2,774 ± 2% | 2,888 (+4.1%) | ❌ (close) |
| Review queue | ≤ 200 pairs | 94 pairs | ✅ |

- **Precision is the target that mattered most, and it holds.** When the pipeline says two records
  are one customer, it is right 998 times in 1,000. Only 3 of 3,470 customers mix two real
  customers: each time, two different shops with the same name in the same province, where at least
  one record had no phone to tell them apart.

### Why recall is low: every missed pair has a cause

| Cause | Missed pairs | What would fix it |
|---|---|---|
| No phone, and a name that identifies nobody (`Boss`, `พี่ชาย`) | 925 (91%) | Better data: no rule can link these without guessing |
| Waiting in the review queue | 79 | A person, about one working day |
| No phone, and the names differ (shop name vs. owner's name) | 14 | Better data |
| Both records have a phone, but we did not link them | **0** | – |

- **The rules are not the problem; the evidence is missing.** Not one missed pair had a phone on
  both sides.
- **The ceiling.** Even perfect rules can only find pairs that have evidence: the best recall this
  data allows is **0.703**. Working through the review queue reaches it (recall 0.703, precision
  0.997, 3,419 customers).
- **The review queue is worth a person's time.** 74 of 94 pairs (79%) really are one customer; the
  3 merges refused by the chain guard were all correctly refused.

| Review reason | Pairs | Really one customer |
|---|---|---|
| Same distinctive name, province unknown | 71 | 55 |
| Similar distinctive name, same province | 20 | 19 |
| Match refused: would join two tax IDs | 3 | 0 |

### How many customers are there?

3,470 is an upper bound: 746 records stand alone with no phone and no distinctive name, and many of
them are probably customers we already know. In real life there is no answer key, so the estimate
must come from our own data:

| System | Records without evidence | Of this system's records **with** a phone, share that belong to a bigger customer | Estimated new customers |
|---|---|---|---|
| ERP | 38 | 0.785 | 8 |
| POS | 84 | 0.648 | 30 |
| LINE | 624 | 0.798 | 126 |

2,724 customers with evidence + 164 estimated new = **2,888**, 4.1% above the truth. Outside the ±2%
target, but much closer than 3,470 (+25%). As a rough range, the answer lies between 2,724 and 3,470.

### The business recommendation

**624 of the 746 records without evidence come from LINE OA**, where a phone number is optional.
Asking for a phone number when a customer follows the LINE OA (for example, in exchange for a
coupon) would fix most of the gap. No amount of matching code can.

### Quality checks on the real output

All pass, and now run with every `pytest`: customer IDs are unique; all 5,233 records map to exactly
one customer; record counts reconcile; no customer holds two tax IDs; phones, tax IDs and provinces
in the master have the clean format; precision stays at or above 0.98; the review queue stays within
200 pairs; every missed pair has a cause.

## Decisions and trade-offs

- **No rule was changed to chase recall** (decision log #26). The only way to raise it is to merge on
  nicknames, which would break precision, the risk ranked first in Step 1. Rules tuned on the answer
  key would also not survive real data.
- **The recall target is reported as missed, with its ceiling** (#27). It was set in Step 1 before
  anyone had looked at the data. Changing a target after seeing the result would hide the finding.
- **The customer count is reported as an estimate with a range** (#28), not as the raw 3,470.
- **The review-queue scenario is reported separately** (#29). It shows what the queue is worth; the
  pipeline itself does not pretend a person has reviewed anything.

## Next step

Step 8: one command runs the whole pipeline, the tests run automatically on every push, and a final
write-up answers the business questions from Step 1.
