"""Fixtures shared by several test files. The full pipeline runs once per test session."""
import pytest

from pipeline.clean import load_raw
from pipeline.golden import build


@pytest.fixture(scope="session")
def raw():
    return load_raw()


@pytest.fixture(scope="session")
def golden(raw):
    """(customer_master, customer_xref) built from data/raw/."""
    return build(raw)
