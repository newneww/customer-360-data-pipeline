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
