# Step 4: Clean and standardise

## Business question

Can every system's records be put into one format, so that the same customer looks the same
wherever it was typed?

## Plan

1. Turn each fixable issue from the [Step 3 issue list](02_explore.md#ranked-issue-list-input-to-step-4)
   into a written rule, with a test that shows the rule on real examples.
2. Never guess: a value that cannot be standardised becomes **missing**, not a best guess.
   A missing phone only loses a clue; a wrong phone could merge two different customers.
3. Output one table with the same columns for all three systems, one row per source record.
4. Prepare what Step 5 needs: a name for comparison (`name_key`) and a flag for names that are
   too common to identify anyone.

## What I did

| File | Purpose |
|---|---|
| [`pipeline/clean.py`](../pipeline/clean.py) | The rules, one small function per field |
| [`tests/test_clean.py`](../tests/test_clean.py) | 53 tests: every phone format, every province spelling, every name pattern |
| [`notebooks/02_clean.ipynb`](../notebooks/02_clean.ipynb) | Each rule shown before and after on the real data |
| `data/clean/customers_clean.csv` | Output, rebuilt with `python -m pipeline.clean` |

| Field | Rule | Example |
|---|---|---|
| `phone` | 10 digits starting with 0 | `+66 81 234 5678` → `0812345678` |
| `tax_id` | 13 digits, no dashes | `1-2345-67890-12-3` → `1234567890123` |
| `province` | Lookup table to the official Thai name | `กทม.`, `Bangkok` → `กรุงเทพมหานคร` |
| `name` | Remove legal prefixes/suffixes, branch tags, emoji, extra spaces | `บจก.ทองดีค้าไม้ (สาขา2)` → `ทองดีค้าไม้` |
| `name_key` | `name` without spaces, lower case | `สมชาย ใจดี` → `สมชายใจดี` |
| `name_is_common` | Name used by 10+ records in one system | `Boss` (51 LINE contacts) → `True` |

## Findings

| Field | Had a value | Spellings before | Spellings after | Lost |
|---|---|---|---|---|
| Phone | 4,277 | 3,941 | 2,592 | 0 |
| Tax ID | 1,375 | 1,350 | 1,338 | 0 |
| Province | 4,531 | 39 | **13** | 0 |
| Name key | 5,233 | 2,850 | 1,692 | 0 |

- **Every value was standardised; none had to be thrown away.** All 5,233 records are kept.
- **The same customer now looks the same.** 917 phones are shared by ERP and POS, and 226 by all
  three systems: slightly more than the rough count in Step 3, which missed some numbers.
- **Names alone are not enough.** In the notebook's example, a shop in the ERP and a POS member
  share a phone, but the POS member gave a personal name, with a typo. Only the phone links them.
- **Even full names repeat.** Besides the 766 LINE nicknames, 4 full names in the POS are used by
  10–13 members each (for example `กาญจนา ใจดี`). In total 809 records are flagged
  `name_is_common`.
- **Testing caught two gaps.** One branch tag had lost its bracket through a typo (`… สาขาใหม่)`)
  and slipped through the first version of the name rule. And the first phone rule turned a Bangkok
  landline `02-123-4567` into the fake mobile `0021234567` by adding a "lost" 0 it never lost. This
  data has no landlines, so the results did not change, but a real company's data would. Both now
  have tests and are fixed.

### Status of the Step 3 issue list

| # | Issue | Status |
|---|---|---|
| 1 | Phone in 6 formats | ✅ Fixed |
| 2 | Phone missing | ➡️ Step 5: match on name + province |
| 3 | Shared nicknames | ✅ Flagged (`name_is_common`) |
| 4 | Legal prefixes, suffixes, branch tags | ✅ Fixed |
| 5 | Duplicates within a system | ➡️ Step 5: match within systems too |
| 6 | Tax ID with dashes | ✅ Fixed |
| 7 | Province spellings | ✅ Fixed |
| 8 | Emoji, extra spaces | ✅ Fixed |
| 9–10 | Province / tax ID missing | Accepted: left empty |

## Decisions and trade-offs

- Unfixable values become missing, never guessed (decision log #12).
- Common names are **flagged, not removed**: the record stays, Step 5 just will not match on its
  name alone (#13).
- "Common" means used by **10 or more records in one system**, the line drawn in Step 3 (#14).
- Cleaning output is not committed; it is rebuilt with one command, so it can never drift from the
  code (#15).

## Next step

Step 5: decide which records are the same customer, using phone, tax ID, `name_key` and province.
