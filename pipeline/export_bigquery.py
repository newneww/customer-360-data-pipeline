"""Step 9: export the customer master and the cross-reference in a form BigQuery loads cleanly.

Writes to data/output/bigquery/:
  customer_master.csv            one row per customer
  customer_master.schema.json    column types and descriptions, for `bq load` or the console
  customer_xref.csv              every source record -> customer_id
  customer_xref.schema.json

What changes compared with the CSVs from Step 6:
  - UTF-8 without a byte-order mark (a BOM can end up inside the first column name)
  - booleans written as true / false, the spelling BigQuery reads
  - every column has a declared type: phone and tax ID are STRING, so no leading zero is lost

Run:  python -m pipeline.export_bigquery     (part of: python -m pipeline.run)
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from pipeline.clean import READ, ROOT
from pipeline.link import OUT

EXPORT = OUT / "bigquery"
DATASET = "customer360"

SCHEMAS = {
    "customer_master": [
        ("customer_id", "STRING", "REQUIRED", "Shared customer ID, C000001 ... ordered by first record date"),
        ("name", "STRING", "NULLABLE", "Best name: ERP > POS > LINE, nicknames last"),
        ("name_source", "STRING", "NULLABLE", "System the name came from: ERP, POS or LINE"),
        ("name_is_common", "BOOLEAN", "NULLABLE", "True if the only name is a nickname such as Boss: do not use in letters"),
        ("phone", "STRING", "NULLABLE", "Most recent phone, 10 digits starting with 0"),
        ("tax_id", "STRING", "NULLABLE", "13-digit tax ID from the ERP"),
        ("province", "STRING", "NULLABLE", "Province most records agree on (official Thai name)"),
        ("in_erp", "BOOLEAN", "REQUIRED", "Has at least one ERP credit account"),
        ("in_pos", "BOOLEAN", "REQUIRED", "Is a POS member at a branch"),
        ("in_line", "BOOLEAN", "REQUIRED", "Follows the LINE Official Account"),
        ("channels", "INTEGER", "REQUIRED", "Number of systems the customer appears in (1-3)"),
        ("records", "INTEGER", "REQUIRED", "Number of source records behind this customer"),
        ("first_seen", "DATE", "REQUIRED", "Earliest record date in any system"),
        ("last_seen", "DATE", "REQUIRED", "Latest record date in any system"),
        ("review_pending", "BOOLEAN", "REQUIRED", "A possible match is waiting in the review queue"),
    ],
    "customer_xref": [
        ("source", "STRING", "REQUIRED", "Source system: ERP, POS or LINE"),
        ("source_id", "STRING", "REQUIRED", "ERP code, POS member ID or LINE user ID"),
        ("customer_id", "STRING", "REQUIRED", "Shared customer ID (customer_master.customer_id)"),
        ("name_raw", "STRING", "NULLABLE", "Name exactly as typed in the source system"),
        ("record_date", "DATE", "REQUIRED", "When the record was created in the source system"),
    ],
}


def schema_json(table: str) -> list[dict]:
    return [{"name": n, "type": t, "mode": m, "description": d} for n, t, m, d in SCHEMAS[table]]


def to_bigquery(df: pd.DataFrame, table: str) -> pd.DataFrame:
    """Order the columns as the schema says and write booleans the way BigQuery reads them."""
    out = df[[name for name, *_ in SCHEMAS[table]]].copy()
    for name, kind, *_ in SCHEMAS[table]:
        if kind == "BOOLEAN":
            out[name] = out[name].map(lambda v: None if pd.isna(v) else str(v).lower())
    return out


def export(tables: dict[str, pd.DataFrame], folder: Path) -> None:
    """Write each table as BigQuery-ready CSV plus its schema file."""
    folder.mkdir(parents=True, exist_ok=True)
    for table, df in tables.items():
        to_bigquery(df, table).to_csv(folder / f"{table}.csv", index=False, encoding="utf-8", lineterminator="\n")
        (folder / f"{table}.schema.json").write_text(json.dumps(schema_json(table), indent=2) + "\n",
                                                     encoding="utf-8")


def main() -> None:
    tables = {table: pd.read_csv(OUT / f"{table}.csv", **READ) for table in SCHEMAS}
    export(tables, EXPORT)
    for table, df in tables.items():
        print(f"{table:<16} {len(df):>6,} rows, {len(SCHEMAS[table])} columns")
    print(f"\nWrote CSV and schema files to {EXPORT.relative_to(ROOT).as_posix()}/ "
          f"(load them into the dataset `{DATASET}`)")


if __name__ == "__main__":
    main()
