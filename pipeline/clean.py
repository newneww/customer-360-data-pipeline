"""Step 2: cleansing and standardisation.

Every source system writes the same facts differently. Before we can compare records
across ERP, POS and LINE we put each field into ONE standard form:

  phone     -> 10 digits starting with 0          "+66 81 234 5678" -> "0812345678"
  tax_id    -> 13 digits, no dashes                "1-2345-67890-12-3" -> "1234567890123"
  province  -> the official Thai name              "กทม." / "Bangkok" -> "กรุงเทพมหานคร"
  name      -> without legal prefixes, suffixes,   "บจก.ทองดีค้าไม้ (สาขา2)" -> "ทองดีค้าไม้"
               branch tags, emoji and extra spaces

Anything that cannot be standardised becomes missing (None) instead of a wrong value:
a missing phone only loses a clue, a wrong phone can merge two different customers.

Run:  python -m pipeline.clean      (writes data/clean/customers_clean.csv)
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"

READ = dict(encoding="utf-8-sig", dtype=str, keep_default_na=False, na_values=[""])


def _is_missing(value) -> bool:
    return value is None or (isinstance(value, float) and pd.isna(value)) or value is pd.NA


# ---------------------------------------------------------------------------
# Phone
# ---------------------------------------------------------------------------
def clean_phone(value) -> str | None:
    """Return a Thai mobile number as 10 digits starting with 0, or None.

    Handles: 081-234-5678, 081 2345678, +66812345678, +66 81 234 5678,
    812345678 (Excel dropped the leading 0) and 0812345678.
    """
    if _is_missing(value):
        return None
    digits = re.sub(r"\D", "", str(value))
    if digits.startswith("66") and len(digits) == 11:   # +66 country code
        digits = "0" + digits[2:]
    elif len(digits) == 9:                               # leading 0 lost
        digits = "0" + digits
    if len(digits) == 10 and digits.startswith("0"):
        return digits
    return None


# ---------------------------------------------------------------------------
# Tax ID
# ---------------------------------------------------------------------------
def clean_tax_id(value) -> str | None:
    """Return a 13-digit tax ID without dashes or spaces, or None."""
    if _is_missing(value):
        return None
    digits = re.sub(r"\D", "", str(value))
    return digits if len(digits) == 13 else None


# ---------------------------------------------------------------------------
# Province
# ---------------------------------------------------------------------------
# Every spelling seen in the raw data -> official Thai name.
# Keys are written as people type them; _province_key() makes the lookup ignore
# upper/lower case, spaces and dots, so "Chon Buri", "Chonburi" and "chonburi" all match.
PROVINCE_ALIASES = {
    "กรุงเทพมหานคร": ["กรุงเทพมหานคร", "กรุงเทพฯ", "กรุงเทพ", "กทม", "กทม.", "Bangkok", "BKK"],
    "นนทบุรี": ["นนทบุรี", "นนท์", "Nonthaburi"],
    "ปทุมธานี": ["ปทุมธานี", "ปทุม", "Pathum Thani"],
    "สมุทรปราการ": ["สมุทรปราการ", "ปากน้ำ", "Samut Prakan"],
    "ชลบุรี": ["ชลบุรี", "ชล", "Chon Buri", "Chonburi"],
    "ระยอง": ["ระยอง", "Rayong"],
    "นครราชสีมา": ["นครราชสีมา", "โคราช", "Nakhon Ratchasima", "Korat"],
    "ขอนแก่น": ["ขอนแก่น", "Khon Kaen"],
    "เชียงใหม่": ["เชียงใหม่", "ชม.", "Chiang Mai"],
    "พิษณุโลก": ["พิษณุโลก", "Phitsanulok"],
    "สุราษฎร์ธานี": ["สุราษฎร์ธานี", "สุราษฎร์", "Surat Thani"],
    "สงขลา": ["สงขลา", "หาดใหญ่", "Songkhla", "Hat Yai"],   # Hat Yai is a city in Songkhla
    "ภูเก็ต": ["ภูเก็ต", "Phuket"],
}


def _province_key(text: str) -> str:
    return re.sub(r"[\s.]", "", str(text)).lower()


PROVINCE_LOOKUP = {
    _province_key(alias): official
    for official, aliases in PROVINCE_ALIASES.items()
    for alias in aliases
}


def clean_province(value) -> str | None:
    """Return the official Thai province name, or None if the spelling is unknown."""
    if _is_missing(value):
        return None
    return PROVINCE_LOOKUP.get(_province_key(value))


# ---------------------------------------------------------------------------
# Name
# ---------------------------------------------------------------------------
# Order matters: the longer form must come before the shorter one ("บริษัท" before "บ.").
_PREFIXES = re.compile(r"^(บริษัท|บจก\.?|บจ\.|หจก\.?|ห้างหุ้นส่วนจำกัด|ร้าน)\s*")
_SUFFIXES = re.compile(r"\s*(จำกัด|\(มหาชน\))\s*$")
_BRANCH = re.compile(r"\s*\(\s*สาขา[^)]*\)\s*")                 # "(สาขา 2)", "(สาขาใหม่)"
_NOT_TEXT = re.compile(r"[^฀-๿a-zA-Z0-9 ]")           # emoji, punctuation


def clean_name(value) -> str | None:
    """Return the customer name without legal prefixes/suffixes, branch tags and emoji.

    "บริษัท ทองดีค้าไม้ จำกัด" -> "ทองดีค้าไม้"
    "  สมชาย  ใจดี "          -> "สมชาย ใจดี"
    "ทองดีค้าไม้ 🏗️"          -> "ทองดีค้าไม้"
    """
    if _is_missing(value):
        return None
    name = str(value)
    name = _BRANCH.sub(" ", name)
    name = re.sub(r"\s+", " ", name).strip()
    name = _PREFIXES.sub("", name)          # before _NOT_TEXT, which would remove the "."
    name = _NOT_TEXT.sub(" ", name)
    name = re.sub(r"\s+", " ", name).strip()
    name = _SUFFIXES.sub("", name)
    name = name.strip()
    return name or None


# ---------------------------------------------------------------------------
# Put the three systems into one table with the same columns
# ---------------------------------------------------------------------------
COLUMNS = ["source", "source_id", "name_raw", "name", "phone", "tax_id", "province"]


def load_raw() -> dict[str, pd.DataFrame]:
    return {
        "ERP": pd.read_csv(RAW / "erp_customers.csv", **READ),
        "POS": pd.read_csv(RAW / "pos_members.csv", **READ),
        "LINE": pd.read_csv(RAW / "line_contacts.csv", **READ),
    }


def standardise(raw: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per source record, same columns for every system, all fields cleaned."""
    erp, pos, line = raw["ERP"], raw["POS"], raw["LINE"]
    parts = [
        pd.DataFrame({"source": "ERP", "source_id": erp["erp_code"], "name_raw": erp["customer_name"],
                      "phone": erp["phone"], "tax_id": erp["tax_id"], "province": erp["province"]}),
        pd.DataFrame({"source": "POS", "source_id": pos["member_id"], "name_raw": pos["member_name"],
                      "phone": pos["phone"], "tax_id": None, "province": pos["province"]}),
        pd.DataFrame({"source": "LINE", "source_id": line["line_user_id"], "name_raw": line["display_name"],
                      "phone": line["phone"], "tax_id": None, "province": line["province"]}),
    ]
    df = pd.concat(parts, ignore_index=True)
    df["name"] = df["name_raw"].map(clean_name)
    df["phone"] = df["phone"].map(clean_phone)
    df["tax_id"] = df["tax_id"].map(clean_tax_id)
    df["province"] = df["province"].map(clean_province)
    return df[COLUMNS]


def report(raw: dict[str, pd.DataFrame], clean: pd.DataFrame) -> None:
    """Print how many values were standardised and how many were lost."""
    raw_all = pd.concat([
        raw["ERP"][["phone", "province"]].assign(tax_id=raw["ERP"]["tax_id"]),
        raw["POS"][["phone", "province"]],
        raw["LINE"][["phone", "province"]],
    ], ignore_index=True)
    print(f"{'field':<10}{'raw variants':>14}{'clean variants':>16}{'had value':>11}{'unusable':>10}")
    for col in ["phone", "tax_id", "province"]:
        had = raw_all[col].notna()
        unusable = (had & clean[col].isna()).sum()
        raw_v = raw_all[col].dropna().nunique()
        clean_v = clean[col].dropna().nunique()
        print(f"{col:<10}{raw_v:>14,}{clean_v:>16,}{had.sum():>11,}{unusable:>10,}")


def main() -> None:
    raw = load_raw()
    clean = standardise(raw)
    CLEAN.mkdir(exist_ok=True)
    out = CLEAN / "customers_clean.csv"
    clean.to_csv(out, index=False, encoding="utf-8-sig")
    print(f"Wrote {len(clean):,} rows to {out.relative_to(ROOT)}\n")
    report(raw, clean)


if __name__ == "__main__":
    main()
