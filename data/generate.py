"""Generate synthetic customer data for BuildMart Supply, a FICTIONAL building-materials
distributor in Thailand.

The same real-world customer shows up in up to three systems, each typed by different
people with different habits:

  erp_customers.csv   B2B credit accounts (hardware stores, contractors)
  pos_members.csv     walk-in members registered at branch counters
  line_contacts.csv   people who added the company's LINE Official Account

The point of the data is that it is MESSY in the ways real customer data is messy:
company prefixes and branch suffixes, typos, phone numbers in five formats, province
names spelled five ways, missing values and duplicate registrations.

truth/customer_truth.csv says which source record belongs to which real customer.
In a real company you never get this file; here it lets us MEASURE how well our
matching works (precision / recall) instead of guessing.

Run:  python data/generate.py
"""
from __future__ import annotations

import random
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_CUSTOMERS = 3000
OUT = Path(__file__).parent

rng = np.random.default_rng(SEED)
random.seed(SEED)

# ---------------------------------------------------------------------------
# Building blocks
# ---------------------------------------------------------------------------
SHOP_WORDS = [
    "เจริญ", "ทรัพย์", "รุ่งเรือง", "มั่นคง", "สมบูรณ์", "โชคดี", "ศรี", "ทอง", "ไพศาล", "พัฒนา",
    "เกษม", "วัฒนา", "สิน", "ชัย", "มงคล", "อุดม", "ประเสริฐ", "ธนา", "กิจ", "บุญ",
]
SHOP_TYPES = ["วัสดุก่อสร้าง", "ค้าวัสดุ", "ค้าไม้", "ฮาร์ดแวร์", "โฮมมาร์ท", "การช่าง", "ก่อสร้าง"]
FIRST_NAMES = [
    "สมชาย", "สมศักดิ์", "วิชัย", "ประเสริฐ", "สุรชัย", "อนุชา", "ธนพล", "กิตติ", "ณัฐพล", "พงศกร",
    "สุดา", "มาลี", "วรรณา", "จันทร์เพ็ญ", "ปราณี", "นภา", "ศิริพร", "กาญจนา", "อรุณี", "พิมพ์ชนก",
]
LAST_NAMES = [
    "ใจดี", "ศรีสุข", "ทองดี", "บุญมา", "แก้วมณี", "สุขสวัสดิ์", "พรหมมา", "จันทร์แก้ว", "วงศ์ใหญ่",
    "รัตนพันธ์", "เพชรรัตน์", "ศรีวงศ์", "มีสุข", "ชัยมงคล", "อินทร์แก้ว",
]
NICKNAMES = ["เฮียตี๋", "เจ๊หมวย", "พี่ชาย", "ช่างเอก", "ช่างหนุ่ม", "Boss", "Ann", "Golf", "Toon", "May"]

# Province -> share of customers, and the ways people actually type it.
PROVINCES = {
    "กรุงเทพมหานคร": (0.24, ["กรุงเทพมหานคร", "กรุงเทพฯ", "กทม", "กทม.", "Bangkok"]),
    "นนทบุรี": (0.08, ["นนทบุรี", "นนท์", "Nonthaburi"]),
    "ปทุมธานี": (0.07, ["ปทุมธานี", "ปทุม", "Pathum Thani"]),
    "สมุทรปราการ": (0.07, ["สมุทรปราการ", "ปากน้ำ", "Samut Prakan"]),
    "ชลบุรี": (0.08, ["ชลบุรี", "ชล", "Chon Buri", "Chonburi"]),
    "ระยอง": (0.05, ["ระยอง", "Rayong"]),
    "นครราชสีมา": (0.07, ["นครราชสีมา", "โคราช", "Nakhon Ratchasima", "Korat"]),
    "ขอนแก่น": (0.06, ["ขอนแก่น", "Khon Kaen"]),
    "เชียงใหม่": (0.07, ["เชียงใหม่", "ชม.", "Chiang Mai"]),
    "พิษณุโลก": (0.04, ["พิษณุโลก", "Phitsanulok"]),
    "สุราษฎร์ธานี": (0.05, ["สุราษฎร์ธานี", "สุราษฎร์", "Surat Thani"]),
    "สงขลา": (0.06, ["สงขลา", "หาดใหญ่", "Songkhla"]),
    "ภูเก็ต": (0.06, ["ภูเก็ต", "Phuket"]),
}
PROV_NAMES = list(PROVINCES)
PROV_P = np.array([v[0] for v in PROVINCES.values()])
PROV_P = PROV_P / PROV_P.sum()

BRANCHES = ["BKK-Rama2", "BKK-Ramindra", "NBI-Rattanathibet", "CBI-Sriracha", "KKN-Mittraphap",
            "CNX-Superhighway", "HDY-Kanchanavanich", "NMA-Friendship"]


def pick(seq):
    return seq[rng.integers(len(seq))]


def chance(p: float) -> bool:
    return rng.random() < p


# ---------------------------------------------------------------------------
# 1. The real customers (what the company would LIKE to know)
# ---------------------------------------------------------------------------
def make_customers(n: int) -> pd.DataFrame:
    rows = []
    for i in range(1, n + 1):
        ctype = rng.choice(["HARDWARE_STORE", "CONTRACTOR", "HOMEOWNER"], p=[0.35, 0.30, 0.35])
        first, last = pick(FIRST_NAMES), pick(LAST_NAMES)
        if ctype == "HARDWARE_STORE":
            name = pick(SHOP_WORDS) + pick(SHOP_WORDS) + pick(SHOP_TYPES)
        elif ctype == "CONTRACTOR":
            name = pick(SHOP_WORDS) + pick(SHOP_WORDS) + "ก่อสร้าง" if chance(0.6) else f"{first} {last}"
        else:
            name = f"{first} {last}"
        rows.append({
            "true_customer_id": f"C{i:05d}",
            "customer_type": ctype,
            "name": name,
            "owner_name": f"{first} {last}",
            "phone": "0" + str(pick([6, 8, 9])) + "".join(str(d) for d in rng.integers(0, 10, 8)),
            "tax_id": "".join(str(d) for d in rng.integers(0, 10, 13)) if ctype != "HOMEOWNER" else None,
            "province": rng.choice(PROV_NAMES, p=PROV_P),
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 2. Ways people mistype things
# ---------------------------------------------------------------------------
def typo(s: str) -> str:
    """One small typo: drop, double or swap a character."""
    if len(s) < 4:
        return s
    i = int(rng.integers(1, len(s) - 2))
    kind = rng.integers(3)
    if kind == 0:
        return s[:i] + s[i + 1:]
    if kind == 1:
        return s[:i] + s[i] + s[i:]
    return s[:i] + s[i + 1] + s[i] + s[i + 2:]


def messy_phone(p: str) -> str | None:
    """Same number, written the way a counter clerk or a customer might."""
    if chance(0.06):
        return None
    style = rng.integers(6)
    if style == 0:
        return p                                   # 0812345678
    if style == 1:
        return f"{p[:3]}-{p[3:6]}-{p[6:]}"         # 081-234-5678
    if style == 2:
        return f"+66{p[1:]}"                       # +66812345678
    if style == 3:
        return f"+66 {p[1:3]} {p[3:6]} {p[6:]}"    # +66 81 234 5678
    if style == 4:
        return p[1:]                               # 812345678 (Excel ate the 0)
    return f"{p[:3]} {p[3:]}"                      # 081 2345678


def messy_province(canonical: str) -> str | None:
    if chance(0.05):
        return None
    return pick(PROVINCES[canonical][1])


def company_style(name: str, ctype: str) -> str:
    """ERP clerks add legal prefixes/suffixes; branches get 'สาขา'."""
    if ctype == "HOMEOWNER" or " " in name:
        return name
    style = rng.integers(5)
    if style == 0:
        return f"บจก.{name}"
    if style == 1:
        return f"บริษัท {name} จำกัด"
    if style == 2:
        return f"หจก. {name}"
    if style == 3:
        return f"ร้าน{name}"
    return f"{name} (สาขา{pick(['1', '2', 'ใหม่'])})"


# ---------------------------------------------------------------------------
# 3. The three source systems
# ---------------------------------------------------------------------------
def make_erp(cust: pd.DataFrame) -> pd.DataFrame:
    # Only businesses have credit accounts, and not all of them.
    pool = cust[cust.customer_type != "HOMEOWNER"].sample(frac=0.75, random_state=SEED)
    rows = []
    for _, c in pool.iterrows():
        copies = 2 if chance(0.04) else 1          # the same shop opened twice
        for _ in range(copies):
            tax = c.tax_id
            if tax and chance(0.25):
                tax = f"{tax[0]}-{tax[1:5]}-{tax[5:10]}-{tax[10:12]}-{tax[12]}"
            if chance(0.08):
                tax = None
            rows.append({
                "erp_code": None,
                "customer_name": typo(company_style(c["name"], c.customer_type)) if chance(0.10)
                else company_style(c["name"], c.customer_type),
                "tax_id": tax,
                "phone": messy_phone(c.phone),
                "province": messy_province(c.province),
                "credit_limit_thb": int(rng.choice([50_000, 100_000, 200_000, 500_000, 1_000_000])),
                "created_date": pd.Timestamp("2019-01-01") + pd.Timedelta(days=int(rng.integers(0, 2400))),
                "_true": c.true_customer_id,
            })
    df = pd.DataFrame(rows).sample(frac=1, random_state=SEED).reset_index(drop=True)
    df["erp_code"] = [f"ERP{100000 + i}" for i in range(len(df))]
    return df


def make_pos(cust: pd.DataFrame) -> pd.DataFrame:
    pool = cust.sample(frac=0.70, random_state=SEED + 1)
    rows = []
    for _, c in pool.iterrows():
        copies = 2 if chance(0.07) else 1          # registered again at another branch
        for _ in range(copies):
            # At the counter people often give the owner's name, not the shop's.
            name = c.owner_name if (c.customer_type != "HOMEOWNER" and chance(0.4)) else c["name"]
            if chance(0.12):
                name = typo(name)
            if chance(0.10):
                name = name.replace(" ", "  ") if " " in name else " " + name + " "
            rows.append({
                "member_id": None,
                "member_name": name,
                "phone": messy_phone(c.phone),
                "branch": pick(BRANCHES),
                "province": messy_province(c.province),
                "registered_at": pd.Timestamp("2021-01-01") + pd.Timedelta(days=int(rng.integers(0, 1800))),
                "_true": c.true_customer_id,
            })
    df = pd.DataFrame(rows).sample(frac=1, random_state=SEED + 1).reset_index(drop=True)
    df["member_id"] = [f"M{200000 + i}" for i in range(len(df))]
    return df


def make_line(cust: pd.DataFrame) -> pd.DataFrame:
    pool = cust.sample(frac=0.50, random_state=SEED + 2)
    rows = []
    for _, c in pool.iterrows():
        style = rng.integers(4)
        if style == 0:
            display = c["name"]
        elif style == 1:
            display = c.owner_name.split()[0]
        elif style == 2:
            display = pick(NICKNAMES)
        else:
            display = c["name"] + " 🏗️"
        rows.append({
            "line_user_id": "U" + "".join(rng.choice(list("0123456789abcdef"), 16)),
            "display_name": display,
            # Only people who filled the sign-up form left a phone number.
            "phone": messy_phone(c.phone) if chance(0.55) else None,
            "province": messy_province(c.province) if chance(0.7) else None,
            "followed_at": pd.Timestamp("2022-06-01") + pd.Timedelta(days=int(rng.integers(0, 1400))),
            "_true": c.true_customer_id,
        })
    return pd.DataFrame(rows).sample(frac=1, random_state=SEED + 2).reset_index(drop=True)


def main() -> None:
    cust = make_customers(N_CUSTOMERS)
    erp, pos, line = make_erp(cust), make_pos(cust), make_line(cust)

    (OUT / "raw").mkdir(exist_ok=True)
    (OUT / "truth").mkdir(exist_ok=True)
    for name, df in [("erp_customers", erp), ("pos_members", pos), ("line_contacts", line)]:
        df.drop(columns="_true").to_csv(OUT / "raw" / f"{name}.csv", index=False, encoding="utf-8-sig")

    truth = pd.concat([
        erp[["erp_code", "_true"]].rename(columns={"erp_code": "source_id"}).assign(source="ERP"),
        pos[["member_id", "_true"]].rename(columns={"member_id": "source_id"}).assign(source="POS"),
        line[["line_user_id", "_true"]].rename(columns={"line_user_id": "source_id"}).assign(source="LINE"),
    ]).rename(columns={"_true": "true_customer_id"})
    truth.to_csv(OUT / "truth" / "customer_truth.csv", index=False, encoding="utf-8-sig")
    cust.to_csv(OUT / "truth" / "customers_true.csv", index=False, encoding="utf-8-sig")

    print(f"ERP  {len(erp):>5} rows")
    print(f"POS  {len(pos):>5} rows")
    print(f"LINE {len(line):>5} rows")
    print(f"Real customers behind them: {truth.true_customer_id.nunique()}")


if __name__ == "__main__":
    main()
