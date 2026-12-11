"""Tests for Step 6 golden-record rules. Run:  pytest"""
import pandas as pd

from pipeline.golden import _most_common, build


def raw(erp=(), pos=(), line=()):
    """Raw records as each system stores them.

    erp rows:  (erp_code, name, tax_id, phone, province, date)
    pos rows:  (member_id, name, phone, province, date)
    line rows: (user_id, name, phone, province, date)
    """
    return {
        "ERP": pd.DataFrame(list(erp), columns=["erp_code", "customer_name", "tax_id", "phone", "province",
                                                "created_date"]).assign(credit_limit_thb="100000"),
        "POS": pd.DataFrame(list(pos), columns=["member_id", "member_name", "phone", "province",
                                                "registered_at"]).assign(branch="BKK-Rama2"),
        "LINE": pd.DataFrame(list(line), columns=["line_user_id", "display_name", "phone", "province",
                                                  "followed_at"]),
    }


ONE_SHOP = raw(
    erp=[("E1", "บจก.ทองดีค้าไม้", "1234567890123", "081-234-5678", "กทม", "2020-01-01")],
    pos=[("M1", "สมชาย ใจดี", "+66 81 234 5678", "Bangkok", "2023-05-01")],
    line=[("U1", "Boss", "0812345678", None, "2025-02-01")],
)


def test_one_customer_one_id_and_every_record_mapped():
    master, xref = build(ONE_SHOP)
    assert len(master) == 1
    assert len(xref) == 3
    assert xref["customer_id"].nunique() == 1
    assert master["customer_id"].iloc[0] == "C000001"


def test_name_comes_from_erp_first():
    master, _ = build(ONE_SHOP)
    row = master.iloc[0]
    assert row["name"] == "ทองดีค้าไม้"
    assert row["name_source"] == "ERP"


def test_name_from_pos_when_no_erp_record():
    master, _ = build(raw(
        pos=[("M1", "ทองดีค้าไม้", "0812345678", None, "2023-05-01")],
        line=[("U1", "ทองดีค้าไม้ 🏗️", "0812345678", None, "2025-02-01")],
    ))
    assert master.iloc[0]["name_source"] == "POS"


def test_tax_id_from_erp():
    master, _ = build(ONE_SHOP)
    assert master.iloc[0]["tax_id"] == "1234567890123"


def test_province_by_majority_and_tie_goes_to_most_recent():
    records = pd.DataFrame({
        "province": ["กรุงเทพมหานคร", "กรุงเทพมหานคร", "ระยอง"],
        "record_date": pd.to_datetime(["2020-01-01", "2021-01-01", "2025-01-01"]),
    })
    assert _most_common(records, "province") == "กรุงเทพมหานคร"
    assert _most_common(records.iloc[1:], "province") == "ระยอง"     # 1 vs 1: the newer record wins


def test_same_phone_but_different_province_is_not_merged():
    # Step 5 sends this pair to review, so the golden record keeps them apart for now
    master, _ = build(raw(
        pos=[("M1", "ทองดีค้าไม้", "0812345678", "กทม", "2023-05-01")],
        line=[("U1", "Boss", "0812345678", "ระยอง", "2025-02-01")],
    ))
    assert len(master) == 2
    assert master["review_pending"].all()


def test_phone_from_the_most_recent_record():
    master, _ = build(raw(
        erp=[("E1", "ทองดีค้าไม้", "1234567890123", "0811111111", "กทม", "2020-01-01"),
             ("E2", "ทองดีค้าไม้", "1234567890123", "0822222222", "กทม", "2024-01-01")],
    ))
    assert len(master) == 1
    assert master.iloc[0]["phone"] == "0822222222"


def test_channel_flags_and_dates():
    master, _ = build(ONE_SHOP)
    row = master.iloc[0]
    assert row["in_erp"] and row["in_pos"] and row["in_line"]
    assert row["channels"] == 3 and row["records"] == 3
    assert str(row["first_seen"]) == "2020-01-01" and str(row["last_seen"]) == "2025-02-01"


def test_nickname_only_customer_keeps_name_but_is_flagged():
    nicknames = [(f"U{i}", "Boss", None, None, "2025-01-01") for i in range(10)]
    master, _ = build(raw(line=nicknames))
    assert len(master) == 10                      # nothing links them: ten separate customers
    assert (master["name"] == "Boss").all()
    assert master["name_is_common"].all()


def test_same_input_gives_same_ids():
    a, _ = build(ONE_SHOP)
    b, _ = build(ONE_SHOP)
    pd.testing.assert_frame_equal(a, b)
