"""Step 7: quality tests on the REAL output, plus unit tests of the metric. Run:  pytest

The unit tests check the arithmetic on examples small enough to count by hand. The quality
tests run the whole pipeline once on data/raw/ and check promises a CRM team relies on.
"""
import pandas as pd
import pytest

from pipeline.clean import PROVINCE_ALIASES, load_raw
from pipeline.evaluate import TARGETS, evaluate, load_truth, pair_metrics
from pipeline.golden import build


# ---------------------------------------------------------------------------
# The metric itself
# ---------------------------------------------------------------------------

def test_perfect_prediction():
    m = pair_metrics(pd.Series([1, 1, 2]), pd.Series(["a", "a", "b"]))
    assert (m["precision"], m["recall"]) == (1.0, 1.0)


def test_pair_metrics_by_hand():
    # truth: {r0, r1, r2} are one customer -> 3 true pairs.  r3 is alone.
    # predicted: {r0, r1} and {r2, r3} -> 2 predicted pairs, of which only r0-r1 is right.
    m = pair_metrics(pd.Series([1, 1, 2, 2]), pd.Series(["a", "a", "a", "b"]))
    assert m["true positives"] == 1
    assert m["precision"] == pytest.approx(1 / 2)
    assert m["recall"] == pytest.approx(1 / 3)


def test_nothing_merged_has_full_precision_and_zero_recall():
    m = pair_metrics(pd.Series([1, 2, 3]), pd.Series(["a", "a", "a"]))
    assert (m["precision"], m["recall"]) == (1.0, 0.0)


# ---------------------------------------------------------------------------
# The real output
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def raw():
    return load_raw()


@pytest.fixture(scope="module")
def golden(raw):
    return build(raw)


@pytest.fixture(scope="module")
def result(raw):
    return evaluate(raw, load_truth())


def test_customer_ids_are_unique(golden):
    master, _ = golden
    assert master["customer_id"].is_unique


def test_every_source_record_has_exactly_one_customer_id(raw, golden):
    _, xref = golden
    assert len(xref) == sum(len(df) for df in raw.values())
    assert xref["source_id"].is_unique
    assert xref["customer_id"].notna().all()


def test_counts_reconcile(golden):
    master, xref = golden
    assert set(xref["customer_id"]) == set(master["customer_id"])
    assert master["records"].sum() == len(xref)
    assert (master["channels"] == master[["in_erp", "in_pos", "in_line"]].sum(axis=1)).all()


def test_no_customer_has_two_tax_ids(result):
    linked = result["linked"]
    assert linked.groupby("cluster")["tax_id"].nunique().max() <= 1


def test_master_values_have_the_clean_format(golden):
    master, _ = golden
    assert master["phone"].dropna().str.fullmatch(r"0\d{9}").all()
    assert master["tax_id"].dropna().str.fullmatch(r"\d{13}").all()
    assert master["province"].dropna().isin(set(PROVINCE_ALIASES)).all()


def test_precision_does_not_fall_below_target(result):
    # A guard against a rule change that merges too eagerly. The answer key only grades here;
    # it never feeds back into the rules.
    assert result["metrics"]["precision"] >= TARGETS["pair precision"]


def test_review_queue_fits_one_working_day(result):
    assert result["review"].loc["total", "pairs"] <= TARGETS["review queue size"]


def test_every_missed_pair_has_a_cause(result):
    missed = result["missed"]
    assert len(missed) == result["metrics"]["true pairs"] - result["metrics"]["true positives"]
    assert missed["cause"].notna().all()
