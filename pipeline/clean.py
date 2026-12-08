"""Step 4: clean and standardise.

Every source system writes the same facts differently. Before records can be compared
across ERP, POS and LINE, each field is put into ONE standard form:

  phone     -> 10 digits starting with 0          "+66 81 234 5678"         -> "0812345678"
  tax_id    -> 13 digits, no dashes                "1-2345-67890-12-3"       -> "1234567890123"
  province  -> the official Thai name              "กทม." / "Bangkok"         -> "กรุงเทพมหานคร"
  name      -> without legal prefixes, suffixes,   "บจก.ทองดีค้าไม้ (สาขา2)"   -> "ทองดีค้าไม้"
               branch tags, emoji and extra spaces
  name_key  -> name without spaces, lower case,    "สมชาย  ใจดี"              -> "สมชายใจดี"
               for comparing names in Step 5

Rule: anything that cannot be standardised becomes missing (None), never a guess.
A missing phone only loses a clue; a wrong phone can merge two different customers.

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

# A name used by this many records in one system is a nickname or a bare first name
# ("Boss", "Ann", "สมชาย"), not an identity. Step 3 found 29 such names in LINE.
COMMON_NAME_MIN_RECORDS = 10


def _is_missing(value) -> bool:
    return value is None or value is pd.NA or (isinstance(value, float) and pd.isna(value))


# ---------------------------------------------------------------------------
# Phone (issue 1 in Step 3)
# ---------------------------------------------------------------------------
def clean_phone(value) -> str | None:
    """Return a Thai mobile number as 10 digits starting with 0, or None.

    Handles 0812345678, 081-234-5678, 081 2345678, +66812345678, +66 81 234 5678
    and 812345678 (Excel dropped the leading 0). Landlines such as 02-123-4567 are not
    mobile numbers and become None.
    """
    if _is_missing(value):
        return None
    digits = re.sub(r"\D", "", str(value))
    if digits.startswith("66") and len(digits) == 11:   # +66 country code
        digits = "0" + digits[2:]
    elif len(digits) == 9 and not digits.startswith("0"):  # leading 0 lost (a 9-digit number
        digits = "0" + digits                                # starting with 0 is a landline)
    if len(digits) == 10 and digits.startswith("0"):
        return digits
    return None


# ---------------------------------------------------------------------------
# Tax ID (issue 6)
# ---------------------------------------------------------------------------
def clean_tax_id(value) -> str | None:
    """Return a 13-digit tax ID without dashes or spaces, or None."""
    if _is_missing(value):
        return None
    digits = re.sub(r"\D", "", str(value))
    return digits if len(digits) == 13 else None


# ---------------------------------------------------------------------------
# Province (issue 7)
# ---------------------------------------------------------------------------
# Every spelling seen in Step 3 -> official Thai name. Lookups ignore case, spaces and dots,
# so "Chon Buri", "Chonburi" and "chonburi" all match.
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
# Name (issues 4 and 8)
# ---------------------------------------------------------------------------
# Longer forms come first, so "บริษัท" is removed whole rather than partly.
_PREFIXES = re.compile(r"^(บริษัท|บจก\.?|บจ\.|หจก\.?|ห้างหุ้นส่วนจำกัด|ร้าน)\s*")
_SUFFIXES = re.compile(r"\s*(จำกัด|\(มหาชน\))\s*$")
# "(สาขา 2)", "(สาขาใหม่)", and typos that lost one bracket: "สาขาใหม่)", "(สาขา2"
_BRANCH = re.compile(r"\s*(\(\s*สาขา[^)]*\)?|สาขา[^()\s]*\))\s*")
_NOT_TEXT = re.compile(r"[^฀-๿a-zA-Z0-9 ]")    # keeps Thai, English, digits, spaces


def clean_name(value) -> str | None:
    """Return the name without legal prefixes/suffixes, branch tags, emoji and extra spaces.

    "บริษัท ทองดีค้าไม้ จำกัด" -> "ทองดีค้าไม้"
    "  สมชาย  ใจดี "          -> "สมชาย ใจดี"
    "ทองดีค้าไม้ 🏗️"          -> "ทองดีค้าไม้"
    """
    if _is_missing(value):
        return None
    name = _BRANCH.sub(" ", str(value))
    name = re.sub(r"\s+", " ", name).strip()
    name = _PREFIXES.sub("", name)          # before _NOT_TEXT, which would remove the "."
    name = _NOT_TEXT.sub(" ", name)
    name = re.sub(r"\s+", " ", name).strip()
    name = _SUFFIXES.sub("", name).strip()
    return name or None


def name_key(name) -> str | None:
    """Name for comparison: no spaces, lower case. "สินมั่นคง ก่อสร้าง" and "สินมั่นคงก่อสร้าง" become equal."""
    if _is_missing(name):
        return None
    return re.sub(r"\s+", "", str(name)).lower() or None


# ---------------------------------------------------------------------------
# One table, same columns for all three systems
# ---------------------------------------------------------------------------
COLUMNS = ["source", "source_id", "name_raw", "name", "name_key", "name_is_common",
           "phone", "tax_id", "province"]


def load_raw() -> dict[str, pd.DataFrame]:
    return {
        "ERP": pd.read_csv(RAW / "erp_customers.csv", **READ),
        "POS": pd.read_csv(RAW / "pos_members.csv", **READ),
        "LINE": pd.read_csv(RAW / "line_contacts.csv", **READ),
    }


def stack(raw: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Put the three systems under the same column names, values still raw."""
    erp, pos, line = raw["ERP"], raw["POS"], raw["LINE"]
    parts = [
        pd.DataFrame({"source": "ERP", "source_id": erp["erp_code"], "name_raw": erp["customer_name"],
                      "phone": erp["phone"], "tax_id": erp["tax_id"], "province": erp["province"]}),
        pd.DataFrame({"source": "POS", "source_id": pos["member_id"], "name_raw": pos["member_name"],
                      "phone": pos["phone"], "tax_id": None, "province": pos["province"]}),
        pd.DataFrame({"source": "LINE", "source_id": line["line_user_id"], "name_raw": line["display_name"],
                      "phone": line["phone"], "tax_id": None, "province": line["province"]}),
    ]
    return pd.concat(parts, ignore_index=True)


def standardise(raw: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per source record, same columns for every system, every field cleaned."""
    df = stack(raw)
    df["name"] = df["name_raw"].map(clean_name)
    df["name_key"] = df["name"].map(name_key)
    df["phone"] = df["phone"].map(clean_phone)
    df["tax_id"] = df["tax_id"].map(clean_tax_id)
    df["province"] = df["province"].map(clean_province)
    records_per_name = df.groupby(["source", "name_key"])["source_id"].transform("count")
    df["name_is_common"] = records_per_name.fillna(0).ge(COMMON_NAME_MIN_RECORDS)
    return df[COLUMNS]


def report(raw: dict[str, pd.DataFrame], clean: pd.DataFrame) -> pd.DataFrame:
    """Per field: how many spellings before and after, and how many values were unusable."""
    before = stack(raw)
    rows = {}
    for col in ["phone", "tax_id", "province", "name_key"]:
        raw_col = "name_raw" if col == "name_key" else col
        had_value = before[raw_col].notna()
        rows[col] = {
            "had a value": int(had_value.sum()),
            "spellings before": before[raw_col].dropna().nunique(),
            "spellings after": clean[col].dropna().nunique(),
            "unusable (set to missing)": int((had_value & clean[col].isna()).sum()),
        }
    return pd.DataFrame(rows).T


def main() -> None:
    raw = load_raw()
    clean = standardise(raw)
    CLEAN.mkdir(exist_ok=True)
    out = CLEAN / "customers_clean.csv"
    clean.to_csv(out, index=False, encoding="utf-8-sig")
    print(f"Wrote {len(clean):,} rows to {out.relative_to(ROOT).as_posix()}\n")
    print(report(raw, clean).to_string())
    print(f"\nRecords with a common name (used by {COMMON_NAME_MIN_RECORDS}+ records in one system): "
          f"{int(clean['name_is_common'].sum()):,}")


if __name__ == "__main__":
    main()
