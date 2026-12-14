"""Step 8: the whole pipeline in one command.

    python -m pipeline.run

Runs every step in order. Each step reads the raw data (or the previous step's output) and writes
to data/clean/ or data/output/. If a step fails, the run stops there. The same input always gives
the same output, byte for byte: the CI workflow runs the pipeline twice and compares checksums.
"""
from __future__ import annotations

import time

from pipeline import clean, evaluate, export_bigquery, golden, link, results

STEPS = [
    ("Step 4: clean", clean.main),
    ("Step 5: match", link.main),
    ("Step 6: golden record", golden.main),
    ("Step 7: evaluate", evaluate.main),
    ("Step 8: business answers", results.main),
    ("Step 9: export for BigQuery", export_bigquery.main),
]


def main() -> None:
    start = time.perf_counter()
    for title, step in STEPS:
        print(f"\n{'=' * 70}\n{title}\n{'=' * 70}")
        t = time.perf_counter()
        step()
        print(f"({time.perf_counter() - t:.1f} s)")
    print(f"\nDone: {len(STEPS)} steps in {time.perf_counter() - start:.0f} s. Outputs are in data/output/")


if __name__ == "__main__":
    main()
