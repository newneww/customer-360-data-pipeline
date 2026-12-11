"""Step 6: golden record. One row and one customer ID per customer.

Step 5 grouped records into customers. Here each group becomes ONE row, and for every field
a written rule decides which record's value survives:

  name       ERP > POS > LINE; within a system the most recent record. Never a common name
             (nickname) if a better one exists; if only a nickname exists, it is kept and
             flagged, so nobody writes "Dear Boss" in a letter.
             Why: ERP names are the registered company names typed by credit clerks; POS names
             are often the owner's personal name; LINE names are chosen by the customer.
  tax_id     from the ERP (the only system that has one).
  phone      from the most recent record that has a phone.
             Why: people change numbers; the latest one is the most likely to answer.
  province   the value most records agree on; a tie goes to the most recent record.

Two outputs:
  customer_master.csv   one row per customer: customer_id, the surviving values, where the
                        customer was found, first and last seen, and whether a match is still
                        waiting in the review queue
  customer_xref.csv     every source record -> its customer_id (ERP code, POS member ID,
                        LINE user ID), so each system can look up the shared ID

Run:  python -m pipeline.golden
"""
from __future__ import annotations

import pandas as pd

from pipeline.clean import ROOT, load_raw, standardise
from pipeline.link import OUT, REVIEW, link

SOURCE_PRIORITY = {"ERP": 0, "POS": 1, "LINE": 2}
DATE_COLUMNS = {"ERP": ("erp_code", "created_date"),
                "POS": ("member_id", "registered_at"),
                "LINE": ("line_user_id", "followed_at")}

MASTER_COLUMNS = ["customer_id", "name", "name_source", "name_is_common", "phone", "tax_id", "province",
                  "in_erp", "in_pos", "in_line", "channels", "records",
                  "first_seen", "last_seen", "review_pending"]


def record_dates(raw: dict[str, pd.DataFrame]) -> pd.Series:
    """When each source record was created (ERP account, POS registration, LINE follow)."""
    parts = [raw[s].set_index(id_col)[date_col].rename("record_date") for s, (id_col, date_col) in DATE_COLUMNS.items()]
    return pd.to_datetime(pd.concat(parts))


def assign_customer_ids(linked: pd.DataFrame) -> pd.Series:
    """Number customers C000001, C000002, ... ordered by their earliest record date, then source ID.

    The same input always gives the same IDs.
    """
    first = linked.groupby("cluster").agg(first_date=("record_date", "min"), first_id=("source_id", "min"))
    order = first.sort_values(["first_date", "first_id"]).index
    ids = {cluster: f"C{n:06d}" for n, cluster in enumerate(order, start=1)}
    return linked["cluster"].map(ids)


def _best_name(group: pd.DataFrame) -> pd.Series:
    candidates = group.dropna(subset=["name"])
    if candidates.empty:
        return pd.Series({"name": None, "name_source": None, "name_is_common": None})
    if (~candidates["name_is_common"]).any():
        candidates = candidates[~candidates["name_is_common"]]
    best = candidates.assign(priority=candidates["source"].map(SOURCE_PRIORITY)) \
        .sort_values(["priority", "record_date"], ascending=[True, False]).iloc[0]
    return pd.Series({"name": best["name"], "name_source": best["source"],
                      "name_is_common": bool(best["name_is_common"])})


def _latest(group: pd.DataFrame, column: str):
    values = group.dropna(subset=[column]).sort_values("record_date", ascending=False)[column]
    return values.iloc[0] if len(values) else None


def _most_common(group: pd.DataFrame, column: str):
    values = group.dropna(subset=[column])
    if values.empty:
        return None
    counts = values[column].value_counts()
    tied = counts[counts == counts.max()].index
    return _latest(values[values[column].isin(tied)], column)


def survive(group: pd.DataFrame) -> pd.Series:
    """Apply the survivorship rules to the records of one customer."""
    sources = set(group["source"])
    return pd.concat([_best_name(group), pd.Series({
        "phone": _latest(group, "phone"),
        "tax_id": _latest(group[group["source"] == "ERP"], "tax_id"),
        "province": _most_common(group, "province"),
        "in_erp": "ERP" in sources,
        "in_pos": "POS" in sources,
        "in_line": "LINE" in sources,
        "channels": len(sources),
        "records": len(group),
        "first_seen": group["record_date"].min().date(),
        "last_seen": group["record_date"].max().date(),
    })])


def build(raw: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (customer_master, customer_xref)."""
    clean = standardise(raw)
    scored, linked = link(clean)
    linked = linked.join(record_dates(raw), on="source_id")
    linked["customer_id"] = assign_customer_ids(linked)

    in_review = set(scored.loc[scored["decision"] == REVIEW, ["left_source_id", "right_source_id"]].stack())
    pending = linked.assign(r=linked["source_id"].isin(in_review)).groupby("customer_id")["r"].any()

    master = linked.groupby("customer_id").apply(survive, include_groups=False)
    master["review_pending"] = pending
    master = master.reset_index()[MASTER_COLUMNS]

    xref = linked[["source", "source_id", "customer_id", "name_raw", "record_date"]] \
        .sort_values(["customer_id", "source", "source_id"]).reset_index(drop=True)
    return master, xref


def main() -> None:
    master, xref = build(load_raw())
    OUT.mkdir(parents=True, exist_ok=True)
    master.to_csv(OUT / "customer_master.csv", index=False, encoding="utf-8-sig")
    xref.to_csv(OUT / "customer_xref.csv", index=False, encoding="utf-8-sig")
    print(f"customers                    {len(master):>6,}")
    print(f"source records mapped        {len(xref):>6,}")
    print(f"customers with a phone       {master['phone'].notna().sum():>6,}")
    print(f"customers in 2+ channels     {(master['channels'] >= 2).sum():>6,}")
    print(f"customers in all 3 channels  {(master['channels'] == 3).sum():>6,}")
    print(f"customers with a review pending {master['review_pending'].sum():>3,}")
    print(f"\nWrote customer_master.csv and customer_xref.csv to {OUT.relative_to(ROOT).as_posix()}/")


if __name__ == "__main__":
    main()
