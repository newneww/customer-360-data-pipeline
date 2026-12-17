"""Step 9: run the BigQuery views for real, in SQLite, on the real output. Run:  pytest

There is no BigQuery in CI, so the views are written in plain SQL that SQLite also runs.
The test exports the data exactly as for BigQuery, loads it into an in-memory SQLite
database, creates the views from sql/02_views.sql and checks their numbers against Python.
The only edits made to the SQL text: the dataset prefix `customer360.` is dropped and
`CREATE OR REPLACE VIEW` becomes `CREATE VIEW` (SQLite has no OR REPLACE for views).
"""
import json
import re
import sqlite3

import pandas as pd
import pytest

from pipeline.clean import ROOT
from pipeline.export_bigquery import SCHEMAS, export

SQL = ROOT / "sql"


def for_sqlite(sql: str) -> str:
    return sql.replace("customer360.", "").replace("CREATE OR REPLACE VIEW", "CREATE VIEW")


@pytest.fixture(scope="module")
def exported(golden, tmp_path_factory):
    master, xref = golden
    folder = tmp_path_factory.mktemp("bigquery")
    export({"customer_master": master, "customer_xref": xref}, folder)
    return folder


@pytest.fixture(scope="module")
def db(exported):
    con = sqlite3.connect(":memory:")
    for table, columns in SCHEMAS.items():
        df = pd.read_csv(exported / f"{table}.csv", dtype=str, keep_default_na=False, na_values=[""])
        for name, kind, *_ in columns:
            if kind == "BOOLEAN":
                df[name] = df[name].map({"true": 1, "false": 0})
            elif kind == "INTEGER":
                df[name] = df[name].astype(int)
        df.to_sql(table, con, index=False)
    con.executescript(for_sqlite((SQL / "02_views.sql").read_text(encoding="utf-8")))
    yield con
    con.close()


def one(db, sql):
    return db.execute(sql).fetchone()[0]


def test_export_has_no_bom_and_lowercase_booleans(exported):
    text = (exported / "customer_master.csv").read_text(encoding="utf-8")
    assert not text.startswith("﻿")
    header, first = text.splitlines()[:2]
    assert header.split(",") == [name for name, *_ in SCHEMAS["customer_master"]]
    assert "true" in first or "false" in first
    assert "True" not in first and "False" not in first


def test_phone_keeps_its_leading_zero(exported):
    df = pd.read_csv(exported / "customer_master.csv", dtype=str)
    assert df["phone"].dropna().str.fullmatch(r"0\d{9}").all()


def test_schema_files_match_the_ddl(exported):
    ddl = (SQL / "01_tables.sql").read_text(encoding="utf-8")
    for table in SCHEMAS:
        schema = json.loads((exported / f"{table}.schema.json").read_text(encoding="utf-8"))
        block = ddl[ddl.index(f"customer360.{table} ("):]
        block = block[:block.index("\n)")]
        columns = re.findall(r"^\s+(\w+)\s+(STRING|BOOL|INT64|DATE)", block, flags=re.M)
        # SQL says BOOL/INT64; schema files use the legacy names BOOLEAN/INTEGER (same types).
        legacy = {"BOOL": "BOOLEAN", "INT64": "INTEGER"}
        assert [(n, legacy.get(t, t)) for n, t in columns] == [(c["name"], c["type"]) for c in schema]


def test_schema_types_are_accepted_by_the_console(exported):
    # The console's "Edit as text" box rejects BOOL and INT64 ("Invalid type BOOL").
    accepted = {"STRING", "BYTES", "INTEGER", "FLOAT", "NUMERIC", "BIGNUMERIC", "BOOLEAN",
                "TIMESTAMP", "DATE", "TIME", "DATETIME", "GEOGRAPHY", "RECORD", "RANGE", "JSON"}
    for table in SCHEMAS:
        schema = json.loads((exported / f"{table}.schema.json").read_text(encoding="utf-8"))
        assert {c["type"] for c in schema} <= accepted


def test_dim_customer_has_one_row_per_customer(db, golden):
    master, _ = golden
    assert one(db, "SELECT COUNT(*) FROM dim_customer") == len(master)
    assert one(db, "SELECT COUNT(DISTINCT customer_id) FROM dim_customer") == len(master)


def test_channel_summary_adds_up(db, golden):
    master, _ = golden
    assert one(db, "SELECT SUM(customers) FROM customer_channel_summary") == len(master)
    assert one(db, "SELECT SUM(customers) FROM customer_channel_summary WHERE channels >= 2") \
        == (master["channels"] >= 2).sum()
    assert one(db, "SELECT customers FROM customer_channel_summary WHERE channel_mix = 'ERP + POS + LINE'") \
        == (master["channels"] == 3).sum()


def test_crm_contacts_match_python(db, golden):
    from pipeline.results import contact_list
    master, _ = golden
    assert one(db, "SELECT COUNT(*) FROM crm_contacts") == len(contact_list(master))


def test_duplicate_erp_accounts_match_python(db, golden):
    _, xref = golden
    expected = (xref[xref["source"] == "ERP"].groupby("customer_id").size() >= 2).sum()
    assert one(db, "SELECT COUNT(*) FROM duplicate_erp_accounts") == expected


def test_province_summary_adds_up(db, golden):
    master, _ = golden
    assert one(db, "SELECT SUM(customers) FROM province_summary") == len(master)


def test_example_queries_run(db):
    text = for_sqlite((SQL / "03_example_queries.sql").read_text(encoding="utf-8"))
    queries = [q for q in text.split(";") if "SELECT" in q]
    assert len(queries) == 5
    results = [db.execute(q).fetchall() for q in queries]
    assert all(results)
    assert len(results[4]) == 3          # ERP100000 belongs to a customer found in all 3 systems
