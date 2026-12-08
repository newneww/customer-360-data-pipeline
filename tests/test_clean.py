"""Tests for Step 4 cleaning rules. Run:  pytest

Each test is one rule from the Step 3 issue list, written as an example a reader can check.
"""
import pandas as pd
import pytest

from pipeline.clean import (
    clean_name, clean_phone, clean_province, clean_tax_id, name_key, standardise,
)


# --- Phone (issue 1) --------------------------------------------------------
@pytest.mark.parametrize("raw", [
    "0812345678",
    "081-234-5678",
    "081 2345678",
    "+66812345678",
    "+66 81 234 5678",
    "812345678",          # Excel dropped the leading 0
])
def test_phone_every_format_becomes_the_same_number(raw):
    assert clean_phone(raw) == "0812345678"


@pytest.mark.parametrize("raw", [
    None, float("nan"), "", "12345", "081234567890", "1812345678",
    "02-123-4567",        # Bangkok landline: must not become the fake mobile 0021234567
])
def test_phone_that_cannot_be_a_mobile_number_becomes_missing(raw):
    assert clean_phone(raw) is None


# --- Tax ID (issue 6) -------------------------------------------------------
@pytest.mark.parametrize("raw", ["1234567890123", "1-2345-67890-12-3", " 1234567890123 "])
def test_tax_id_keeps_only_13_digits(raw):
    assert clean_tax_id(raw) == "1234567890123"


@pytest.mark.parametrize("raw", [None, "123456789012", "12345678901234"])
def test_tax_id_with_wrong_length_becomes_missing(raw):
    assert clean_tax_id(raw) is None


# --- Province (issue 7) -----------------------------------------------------
@pytest.mark.parametrize("raw", ["กรุงเทพมหานคร", "กรุงเทพฯ", "กทม", "กทม.", "Bangkok", "bangkok", " BANGKOK "])
def test_province_bangkok_spellings(raw):
    assert clean_province(raw) == "กรุงเทพมหานคร"


@pytest.mark.parametrize("raw, expected", [
    ("โคราช", "นครราชสีมา"),
    ("Korat", "นครราชสีมา"),
    ("ชม.", "เชียงใหม่"),
    ("นนท์", "นนทบุรี"),
    ("ปากน้ำ", "สมุทรปราการ"),
    ("Chon Buri", "ชลบุรี"),
    ("Chonburi", "ชลบุรี"),
    ("หาดใหญ่", "สงขลา"),
])
def test_province_nicknames_and_english(raw, expected):
    assert clean_province(raw) == expected


def test_unknown_province_becomes_missing_not_a_guess():
    assert clean_province("Atlantis") is None
    assert clean_province(None) is None


# --- Name (issues 4 and 8) --------------------------------------------------
@pytest.mark.parametrize("raw", [
    "ทองดีค้าไม้",
    "บจก.ทองดีค้าไม้",
    "บจ.ทองดีค้าไม้",
    "บริษัท ทองดีค้าไม้ จำกัด",
    "หจก. ทองดีค้าไม้",
    "ร้านทองดีค้าไม้",
    "ทองดีค้าไม้ (สาขา2)",
    "ทองดีค้าไม้ (สาขาใหม่)",
    "ทองดีค้าไม้ สาขาใหม่)",    # typo lost the opening bracket
    "ทองดีค้าไม้ (สาขา2",       # typo lost the closing bracket
    "ทองดีค้าไม้ 🏗️",
    "  ทองดีค้าไม้ ",
])
def test_company_name_without_prefix_suffix_branch_or_emoji(raw):
    assert clean_name(raw) == "ทองดีค้าไม้"


def test_person_name_keeps_one_space_between_first_and_last_name():
    assert clean_name("  สมชาย  ใจดี ") == "สมชาย ใจดี"


def test_name_that_is_only_emoji_becomes_missing():
    assert clean_name("🏗️") is None


def test_name_key_ignores_spaces_and_case():
    assert name_key("สินมั่นคง ก่อสร้าง") == name_key("สินมั่นคงก่อสร้าง")
    assert name_key("Boss") == name_key("boss")
    assert name_key(None) is None


# --- The whole table --------------------------------------------------------
def _raw(erp_names=("บจก.ทองดีค้าไม้",), line_names=("Boss",)):
    erp = pd.DataFrame({"erp_code": [f"E{i}" for i in range(len(erp_names))], "customer_name": list(erp_names),
                        "tax_id": None, "phone": "081-234-5678", "province": "กทม"})
    pos = pd.DataFrame({"member_id": ["M1"], "member_name": ["ทองดีค้าไม้"],
                        "phone": "+66 81 234 5678", "province": "Bangkok"})
    line = pd.DataFrame({"line_user_id": [f"U{i}" for i in range(len(line_names))],
                         "display_name": list(line_names), "phone": None, "province": None})
    return {"ERP": erp, "POS": pos, "LINE": line}


def test_same_shop_in_two_systems_looks_identical_after_cleaning():
    clean = standardise(_raw())
    erp, pos = clean[clean.source == "ERP"].iloc[0], clean[clean.source == "POS"].iloc[0]
    for col in ["name_key", "phone", "province"]:
        assert erp[col] == pos[col]


def test_one_row_per_source_record_and_ids_kept():
    raw = _raw()
    clean = standardise(raw)
    assert len(clean) == sum(len(d) for d in raw.values())
    assert clean["source_id"].is_unique


def test_name_used_by_ten_records_in_one_system_is_flagged_common():
    clean = standardise(_raw(line_names=["Boss"] * 10 + ["ทองดีค้าไม้"]))
    line = clean[clean.source == "LINE"].set_index("name")["name_is_common"]
    assert line["Boss"].all()
    assert not line["ทองดีค้าไม้"]
