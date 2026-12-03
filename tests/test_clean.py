"""Tests for Step 2. Run:  pytest"""
import pytest

from pipeline.clean import clean_name, clean_phone, clean_province, clean_tax_id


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


@pytest.mark.parametrize("raw", [None, float("nan"), "", "12345", "081234567890", "1812345678"])
def test_phone_that_cannot_be_a_mobile_number_becomes_missing(raw):
    assert clean_phone(raw) is None


@pytest.mark.parametrize("raw", ["1234567890123", "1-2345-67890-12-3", " 1234567890123 "])
def test_tax_id_keeps_only_13_digits(raw):
    assert clean_tax_id(raw) == "1234567890123"


@pytest.mark.parametrize("raw", [None, "123456789012", "12345678901234"])
def test_tax_id_with_wrong_length_becomes_missing(raw):
    assert clean_tax_id(raw) is None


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


def test_unknown_province_becomes_missing():
    assert clean_province("Atlantis") is None
    assert clean_province(None) is None


@pytest.mark.parametrize("raw", [
    "ทองดีค้าไม้",
    "บจก.ทองดีค้าไม้",
    "บจ.ทองดีค้าไม้",
    "บริษัท ทองดีค้าไม้ จำกัด",
    "หจก. ทองดีค้าไม้",
    "ร้านทองดีค้าไม้",
    "ทองดีค้าไม้ (สาขา2)",
    "ทองดีค้าไม้ (สาขาใหม่)",
    "ทองดีค้าไม้ 🏗️",
    "  ทองดีค้าไม้ ",
])
def test_company_name_without_prefix_suffix_branch_or_emoji(raw):
    assert clean_name(raw) == "ทองดีค้าไม้"


def test_person_name_keeps_one_space_between_first_and_last_name():
    assert clean_name("  สมชาย  ใจดี ") == "สมชาย ใจดี"


def test_name_that_is_only_emoji_becomes_missing():
    assert clean_name("🏗️") is None
