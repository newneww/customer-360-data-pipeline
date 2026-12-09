"""Tests for Step 5 matching rules. Run:  pytest

Each test builds a few cleaned records by hand and checks one rule.
"""
import pandas as pd

from pipeline.link import MATCH, NO, REVIEW, link


def records(*rows):
    """Cleaned records. Each row: (source, source_id, name_key, phone, tax_id, province[, common])."""
    out = []
    for r in rows:
        source, source_id, key, phone, tax, province = r[:6]
        out.append({"source": source, "source_id": source_id, "name_raw": key, "name": key,
                    "name_key": key, "name_is_common": r[6] if len(r) > 6 else False,
                    "phone": phone, "tax_id": tax, "province": province})
    return pd.DataFrame(out)


def same_customer(linked, a, b):
    c = linked.set_index("source_id")["cluster"]
    return c[a] == c[b]


def decision(scored, a, b):
    hit = scored[((scored.left_source_id == a) & (scored.right_source_id == b))
                 | ((scored.left_source_id == b) & (scored.right_source_id == a))]
    return None if hit.empty else hit.iloc[0]["decision"]


def test_same_phone_across_systems_is_one_customer():
    df = records(("ERP", "E1", "ทองดีค้าไม้", "0812345678", None, "ระยอง"),
                 ("POS", "M1", "สมชายใจดี", "0812345678", None, "ระยอง"))
    scored, linked = link(df)
    assert decision(scored, "E1", "M1") == MATCH
    assert same_customer(linked, "E1", "M1")


def test_same_tax_id_is_one_customer():
    df = records(("ERP", "E1", "ทองดีค้าไม้", None, "1234567890123", "ระยอง"),
                 ("ERP", "E2", "ทองดีการค้า", None, "1234567890123", None))
    scored, linked = link(df)
    assert decision(scored, "E1", "E2") == MATCH


def test_same_name_but_different_phones_are_different_customers():
    df = records(("POS", "M1", "สมชายใจดี", "0811111111", None, "ระยอง"),
                 ("POS", "M2", "สมชายใจดี", "0822222222", None, "ระยอง"))
    scored, linked = link(df)
    assert decision(scored, "M1", "M2") is None      # the name is shared by two phones: not compared
    assert not same_customer(linked, "M1", "M2")


def test_same_name_and_province_but_different_tax_ids_is_no_match():
    df = records(("ERP", "E1", "ทองดีค้าไม้", None, "1111111111111", "ระยอง"),
                 ("ERP", "E2", "ทองดีค้าไม้", None, "2222222222222", "ระยอง"))
    scored, linked = link(df)
    assert decision(scored, "E1", "E2") == NO
    assert not same_customer(linked, "E1", "E2")


def test_name_seen_with_two_phones_is_not_used_to_match_a_third_record():
    df = records(("POS", "M1", "สมชายใจดี", "0811111111", None, "ระยอง"),
                 ("POS", "M2", "สมชายใจดี", "0822222222", None, "ระยอง"),
                 ("LINE", "U1", "สมชายใจดี", None, None, "ระยอง"))
    _, linked = link(df)
    assert not same_customer(linked, "U1", "M1")
    assert not same_customer(linked, "U1", "M2")


def test_common_name_alone_never_matches():
    df = records(("LINE", "U1", "boss", None, None, "ระยอง", True),
                 ("LINE", "U2", "boss", None, None, "ระยอง", True))
    scored, linked = link(df)
    assert decision(scored, "U1", "U2") is None      # not even compared
    assert not same_customer(linked, "U1", "U2")


def test_distinctive_name_and_same_province_without_phones_is_a_match():
    df = records(("ERP", "E1", "ทองดีค้าไม้", "0812345678", None, "ระยอง"),
                 ("LINE", "U1", "ทองดีค้าไม้", None, None, "ระยอง"))
    scored, _ = link(df)
    assert decision(scored, "E1", "U1") == MATCH


def test_distinctive_name_with_unknown_province_goes_to_review():
    df = records(("ERP", "E1", "ทองดีค้าไม้", "0812345678", None, "ระยอง"),
                 ("LINE", "U1", "ทองดีค้าไม้", None, None, None))
    scored, linked = link(df)
    assert decision(scored, "E1", "U1") == REVIEW
    assert not same_customer(linked, "E1", "U1")


def test_name_with_one_typo_in_same_province_goes_to_review():
    df = records(("ERP", "E1", "ทรัพย์อุดมก่อสร้าง", None, None, "ระยอง"),
                 ("POS", "M1", "ทรัพย์ออุดมก่อสร้าง", None, None, "ระยอง"))
    scored, _ = link(df)
    assert decision(scored, "E1", "M1") == REVIEW


def test_two_companies_with_one_name_are_not_chained_through_a_third_record():
    # Two ERP accounts, same name, different tax IDs: two companies.
    # A LINE contact with the same name matches each one on its own; together they must not merge.
    df = records(("ERP", "E1", "ทรัพย์อุดมก่อสร้าง", None, "1111111111111", "ระยอง"),
                 ("ERP", "E2", "ทรัพย์อุดมก่อสร้าง", None, "2222222222222", "ระยอง"),
                 ("LINE", "U1", "ทรัพย์อุดมก่อสร้าง", None, None, "ระยอง"))
    scored, linked = link(df)
    assert not same_customer(linked, "E1", "E2")
    assert (scored["reason"].str.startswith("match refused")).sum() == 1


def test_records_sharing_nothing_are_never_compared():
    df = records(("ERP", "E1", "ทองดีค้าไม้", "0811111111", None, "ระยอง"),
                 ("POS", "M1", "สมชายใจดี", "0822222222", None, "ภูเก็ต"))
    scored, _ = link(df)
    assert scored.empty
