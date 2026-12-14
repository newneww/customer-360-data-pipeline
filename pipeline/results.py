"""Step 8: answers for the business, team by team, and a contact list the CRM team can use.

Reads the outputs of Steps 6 and 7 from data/output/ and answers the questions from Step 1:
who are our customers, really, and which of them buy in more than one channel?

The answer key is NOT used here: every number on this page could be produced on real data.

Run:  python -m pipeline.results     (or the whole pipeline: python -m pipeline.run)
"""
from __future__ import annotations

import pandas as pd

from pipeline.clean import READ, ROOT, load_raw, standardise
from pipeline.evaluate import estimate_count
from pipeline.link import OUT, distinctive_names, link

CONTACT_COLUMNS = ["customer_id", "name", "phone", "province", "in_erp", "in_pos", "in_line", "channels"]


def load_outputs() -> tuple[pd.DataFrame, pd.DataFrame]:
    master = pd.read_csv(OUT / "customer_master.csv", **READ)
    xref = pd.read_csv(OUT / "customer_xref.csv", **READ)
    for col in ["in_erp", "in_pos", "in_line", "name_is_common", "review_pending"]:
        master[col] = master[col].eq("True")
    master["channels"] = master["channels"].astype(int)
    return master, xref


def business_answers(master: pd.DataFrame, xref: pd.DataFrame, raw: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per answer: the team that asked, the question, the number, and what it means."""
    clean = standardise(raw).reset_index(drop=True)
    _, linked = link(clean)
    estimate = estimate_count(linked, distinctive_names(clean))
    low, high, best = estimate.attrs["customers with evidence"], estimate.attrs["customers found"], \
        estimate.attrs["estimate"]

    n = len(master)
    multi = int((master["channels"] >= 2).sum())
    erp_accounts = xref[xref["source"] == "ERP"].groupby("customer_id").size()
    line = xref[xref["source"] == "LINE"].merge(master[["customer_id", "phone"]], on="customer_id")
    line_phone = raw["LINE"].set_index("line_user_id")["phone"].reindex(line["source_id"]).to_numpy()
    line_gained = int((pd.isna(line_phone) & line["phone"].notna().to_numpy()).sum())
    records = sum(len(df) for df in raw.values())

    rows = [
        ("Management", "How many customers do we have?", f"about {best:,} (between {low:,} and {high:,})",
         f"Not {records:,}: that is the sum of three systems that count the same customer up to 3 times."),
        ("Sales", "Which customers buy in more than one channel?", f"{multi:,} ({multi / n:.0%})",
         "Found in 2 or more systems; the list is in customer_master.csv (channels >= 2)."),
        ("Sales", "Which credit customers also walk in at a branch?",
         f"{int((master['in_erp'] & master['in_pos']).sum()):,}",
         "A walk-in member who is already a credit customer: call them as one account."),
        ("Sales", "Which customers use all three channels?", f"{int((master['channels'] == 3).sum()):,}",
         "The most engaged customers."),
        ("CRM", "How many customers can we call?", f"{int(master['phone'].notna().sum()):,}",
         "One phone per customer: no shop gets the same campaign three times."),
        ("CRM", "LINE followers who left no phone, now reachable by phone", f"{line_gained:,}",
         "Their phone came from the ERP or the POS."),
        ("CRM", "Customers known only by a nickname", f"{int(master['name_is_common'].eq(True).sum()):,}",
         "Flagged name_is_common: do not use this name in a letter."),
        ("Credit control", "Customers with two or more ERP accounts", f"{int((erp_accounts >= 2).sum()):,}",
         "Duplicate credit accounts: check before approving more credit."),
        ("Data team", "Matches waiting for a person to check", f"{int(master['review_pending'].sum()):,} customers",
         "review_queue.csv: about one working day."),
    ]
    return pd.DataFrame(rows, columns=["team", "question", "answer", "what it means"])


def contact_list(master: pd.DataFrame) -> pd.DataFrame:
    """Customers the CRM team can call today: they have a phone and no match is waiting for review."""
    ready = master[master["phone"].notna() & ~master["review_pending"]]
    return ready[CONTACT_COLUMNS].sort_values("customer_id").reset_index(drop=True)


def main() -> None:
    master, xref = load_outputs()
    answers = business_answers(master, xref, load_raw())
    contacts = contact_list(master)
    answers.to_csv(OUT / "business_answers.csv", index=False, encoding="utf-8-sig")
    contacts.to_csv(OUT / "crm_contact_list.csv", index=False, encoding="utf-8-sig")
    for team, group in answers.groupby("team", sort=False):
        print(team)
        for row in group.itertuples():
            print(f"  {row.question:<58} {row.answer}")
    print(f"\nCRM contact list: {len(contacts):,} customers with a phone and nothing waiting for review")
    print(f"Wrote business_answers.csv and crm_contact_list.csv to {OUT.relative_to(ROOT).as_posix()}/")


if __name__ == "__main__":
    main()
