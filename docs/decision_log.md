# Decision log

Every choice that shaped the project, with the options considered and the reason. Newest last.

| # | Date | Step | Decision | Options considered | Why |
|---|---|---|---|---|---|
| 1 | 2026-12-08 | 1 | Use **synthetic** data for a fictional company | Public dataset; real company data | No real personal data can be published (PDPA). Synthetic data also gives a known right answer to measure against. |
| 2 | 2026-12-08 | 1 | Precision target (0.98) **higher** than recall target (0.90) | Equal targets; optimise F1 only | Merging two different customers is costlier than leaving a duplicate, which is already today's situation. |
| 3 | 2026-12-08 | 1 | Uncertain matches go to a **review queue** for a person | Fully automatic; fully manual | Automatic for clear cases keeps cost low; a person decides the grey zone, sized to about one working day. |
| 4 | 2026-12-08 | 1 | The truth file is used **only for evaluation** | Use it to tune or train matching | Real companies never have it. Using it as input would make the results look better than they could be in practice. |
| 5 | 2026-12-08 | 1 | Write the problem, metrics and plan **before** code | Explore first, plan later | Agree on what "good" means first, so results cannot be re-defined to fit what was built. |
| 6 | 2026-12-08 | 2 | Random 13-digit tax IDs, no check digit | Valid Thai tax IDs with checksum | The project is about matching, not tax-ID validation; a checksum would add work without changing the result. |
| 7 | 2026-12-08 | 2 | Fixed seed (42) and generated CSVs committed to the repo | Generate on the fly; download from elsewhere | Anyone gets identical data, and readers can open the files on GitHub without running code. |
| 8 | 2026-12-08 | 3 | Explore **without** the answer key | Peek at the truth file to see what to look for | Shows only what the company could see itself, so the issue list is honest. |
| 9 | 2026-12-08 | 3 | Rank issues by **impact on matching**, not by row count | Rank by number of rows affected | A few hundred broken phones matter more than thousands of emoji. |
| 10 | 2026-12-08 | 3 | Rough phone clean only to count; real rule in Step 4 with tests | Write the final rule now | Exploration should be fast; rules that ship need tests. |
| 11 | 2026-12-08 | 3 | Tables only in notebooks, no charts | matplotlib charts | Thai text in charts needs extra font setup; tables carry the same numbers and render on GitHub. |
| 12 | 2026-12-08 | 4 | Values that cannot be standardised become **missing** | Best guess (e.g. nearest province) | A wrong value can cause a false merge; a missing one only loses a clue. Fits the precision-first target. |
| 13 | 2026-12-08 | 4 | Common names are **flagged**, not removed | Drop the name; drop the record | The record may still match on phone; only matching on the name alone is unsafe. |
| 14 | 2026-12-08 | 4 | "Common" = used by 10+ records in one system | A fixed list of nicknames | Catches nicknames, bare first names and repeated full names alike, without hand-made lists. |
| 15 | 2026-12-08 | 4 | Cleaning output (`data/clean/`) not committed | Commit the CSV | Rebuilt by one command, so it can never drift from the code. |
| 16 | 2026-12-09 | 5 | Readable **rules** decide each pair, not a weighted score | Weighted score with thresholds tuned on a labelled sample (the original plan) | Rules can be explained line by line to a manager, and need no labelled data, which only the answer key could provide. |
| 17 | 2026-12-09 | 5 | A name is evidence only if not common **and** never seen with two phones | Use every non-common name; a fixed nickname list | The data itself proves 549 names belong to several people, including full names and shop names. |
| 18 | 2026-12-09 | 5 | Similar names (≥ 90/100) go to **review**, never auto-match | Auto-match above a similarity threshold | One letter can be a typo or a different shop; a person is cheaper than a wrong merge. |
| 19 | 2026-12-09 | 5 | Merge strongest evidence first; **refuse** merges that join two tax IDs (or two phones, for name evidence) | Plain connected components | A real chain merged two companies through a third record in the first version. |
| 20 | 2026-12-09 | 5 | Records with no usable evidence stay as their **own** customer | Attach them to the closest name | Overstates the count (upper bound 3,470) but never merges two different customers. |
| 21 | 2026-12-11 | 6 | Name priority **ERP > POS > LINE**, most recent within a system, nicknames last | Longest name; most frequent name | The ERP holds the registered company name that sales and finance recognise; POS often has the owner's name; LINE names are self-chosen. |
| 22 | 2026-12-11 | 6 | Phone from the **most recent** record | Phone from the ERP; most frequent phone | People change numbers; the latest one is the most likely to answer. |
| 23 | 2026-12-11 | 6 | Province by **majority**, ties to the most recent | Province from the ERP | One mistyped record should not move a customer to another province. |
| 24 | 2026-12-11 | 6 | Customer IDs numbered by **first record date** | Random IDs; hash of source IDs | Deterministic and readable. Limitation: adding older data would shift IDs; production would store issued IDs. |
| 25 | 2026-12-11 | 6 | Nickname-only customers **kept and flagged** (`name_is_common`) | Drop them from the master | They are still customers; the flag stops the CRM team from addressing a letter to "Boss". |
| 26 | 2026-12-14 | 7 | **No rule changed** to chase recall after seeing the answer key | Merge on nicknames; lower the name-similarity threshold | 91% of missed pairs have no evidence at all; merging on nicknames would break precision, and rules tuned on the answer key do not survive real data. |
| 27 | 2026-12-14 | 7 | Recall target reported as **missed**, with its ceiling (0.703) | Lower the target to what was reached | The target was set before seeing the data; moving it afterwards would hide the finding that the data, not the rules, limits recall. |
| 28 | 2026-12-14 | 7 | Customer count reported as an **estimate (2,888) with a range** (2,724–3,470) | Report the raw 3,470 | The raw count is an upper bound; the estimate uses only our own data, so it works where no answer key exists. |
| 29 | 2026-12-14 | 7 | "If the review queue were worked through" reported **separately** | Accept review pairs inside the pipeline | The pipeline must not pretend a person has checked something; the scenario shows what the queue is worth. |
| 30 | 2026-12-14 | 8 | `pipeline/run.py` calls each step's own `main()` in order | One function that passes data in memory; a workflow tool (Airflow, Prefect) | Every step stays runnable and readable on its own; the cost is about 20 s of repeated matching. A workflow tool is too much for five steps. |
| 31 | 2026-12-14 | 8 | CI runs the pipeline **twice** and compares checksums of every output | Trust that a fixed seed is enough | Reproducibility was a Step 1 target; a machine check catches a hidden source of randomness (e.g. unordered sets) the day it appears. |
| 32 | 2026-12-14 | 8 | CRM contact list **leaves out** customers with a match waiting for review | Include everyone with a phone | A pending match may still change who the customer is; 63 fewer calls is cheaper than one call under the wrong name. |
| 33 | 2026-12-14 | 9 | A separate **BigQuery export** (UTF-8 without BOM, `true`/`false`, schema files) | Load the Step 6 CSVs directly | The Step 6 files have a byte-order mark and `True`/`False`; a BOM can end up inside the first column name. |
| 34 | 2026-12-14 | 9 | Phone and tax ID typed **STRING** | INT64 | As a number, `0816637876` becomes `816637876`; nobody does arithmetic on a phone. |
| 35 | 2026-12-14 | 9 | Views in **plain SQL**, tested in SQLite in CI | BigQuery-only SQL (`COUNTIF`, `SAFE_DIVIDE`); no tests | CI has no BigQuery; plain SQL lets every view be checked against the Python numbers on every push. |
| 36 | 2026-12-14 | 9 | Load through the **console (BigQuery Sandbox)** or `bq` with the user's own login | A service-account key stored for automation | No secret in the repository; the Sandbox is free and needs no credit card. |
| 37 | 2026-12-17 | 9 | Schema files use **BOOLEAN / INTEGER**; the SQL DDL keeps BOOL / INT64 | BOOL / INT64 everywhere | Found when loading for real: the console's *Edit as text* box rejects `BOOL` ("Invalid type BOOL"). The legacy names are the same types and `bq` accepts both. A test now checks the schema files use only types the console accepts. |
