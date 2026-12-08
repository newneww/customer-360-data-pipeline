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
