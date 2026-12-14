"""Step 7: evaluate. Did the pipeline reach the targets set in Step 1, and if not, why not?

This is the ONLY module that reads the answer key in data/truth/. It reads it to grade the
result, never to change a rule: a rule tuned on the answer key would look perfect here and
fail on real data, where no answer key exists.

What it measures:

  pair precision   of the record pairs we put in one customer, how many really are one customer
  pair recall      of the record pairs that really are one customer, how many we put together
  customer count   how many customers we found, against the true 2,774
  count estimate   a count estimate that does NOT use the answer key (see estimate_count)
  review queue     how many review pairs really are the same customer
  missed pairs     every missed pair gets ONE cause, so we know what would fix it

Run:  python -m pipeline.evaluate
"""
from __future__ import annotations

from itertools import combinations

import pandas as pd

from pipeline.clean import READ, ROOT, load_raw, standardise
from pipeline.link import OUT, REVIEW, distinctive_names, link

TRUTH = ROOT / "data" / "truth" / "customer_truth.csv"

TARGETS = {"pair precision": 0.98, "pair recall": 0.90, "count error": 0.02, "review queue size": 200}

CAUSE_REVIEW = "waiting in the review queue"
CAUSE_NO_EVIDENCE = "no phone, and a name that identifies nobody"
CAUSE_NAMES_DIFFER = "no phone, and the names differ"
CAUSE_PHONES_DIFFER = "both have a phone, but different ones"


# ---------------------------------------------------------------------------
# 1. Pairwise metrics
# ---------------------------------------------------------------------------

def _pairs(n: pd.Series) -> int:
    return int((n * (n - 1) // 2).sum())


def pair_metrics(predicted: pd.Series, true: pd.Series) -> dict[str, float]:
    """Precision, recall and F1 over record pairs.

    predicted and true are two labels for the same records (same index). A pair of records
    counts as "together" if both records carry the same label.
    """
    both = pd.DataFrame({"p": predicted, "t": true})
    together_both = _pairs(both.groupby(["p", "t"]).size())
    together_pred = _pairs(both.groupby("p").size())
    together_true = _pairs(both.groupby("t").size())
    precision = together_both / together_pred if together_pred else 1.0
    recall = together_both / together_true if together_true else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"true positives": together_both, "predicted pairs": together_pred, "true pairs": together_true,
            "precision": precision, "recall": recall, "f1": f1}


# ---------------------------------------------------------------------------
# 2. Customer count without the answer key
# ---------------------------------------------------------------------------

def no_evidence(linked: pd.DataFrame, distinctive: set[str]) -> pd.Series:
    """Records the rules could never link to another system: alone, no phone, no distinctive name.

    A tax ID does not count here: only the ERP has tax IDs, so it cannot link to POS or LINE.
    """
    return (linked["cluster_size"] == 1) & linked["phone"].isna() & ~linked["name_key"].isin(distinctive)


def estimate_count(linked: pd.DataFrame, distinctive: set[str]) -> pd.DataFrame:
    """Estimate the true number of customers without reading the answer key.

    The records with no evidence are counted as customers, but many of them are probably
    customers we already know. How many? Look at records of the SAME system that do have a
    phone: the share of them that turned out to belong to a bigger customer is our best guess
    for the share of no-evidence records that are duplicates too.
    """
    blind = no_evidence(linked, distinctive)
    rows = []
    for source in ["ERP", "POS", "LINE"]:
        reference = linked[(linked["source"] == source) & linked["phone"].notna()]
        duplicate_share = (reference["cluster_size"] > 1).mean()
        n = int((blind & (linked["source"] == source)).sum())
        rows.append({"source": source, "records without evidence": n,
                     "share with a phone that belong to a bigger customer": round(duplicate_share, 3),
                     "estimated new customers": round(n * (1 - duplicate_share), 1)})
    table = pd.DataFrame(rows)
    table.attrs["customers found"] = linked["cluster"].nunique()
    table.attrs["customers with evidence"] = linked["cluster"].nunique() - int(blind.sum())
    table.attrs["estimate"] = round(table.attrs["customers with evidence"] + table["estimated new customers"].sum())
    return table


# ---------------------------------------------------------------------------
# 3. Review queue and missed pairs
# ---------------------------------------------------------------------------

def review_accuracy(scored: pd.DataFrame, truth: pd.Series) -> pd.DataFrame:
    """For each review reason: how many pairs, and how many really are the same customer."""
    review = scored[scored["decision"] == REVIEW]
    same = review["left_source_id"].map(truth).eq(review["right_source_id"].map(truth))
    table = same.groupby(review["reason"]).agg(pairs="size", really_same="sum")
    table.loc["total"] = table.sum()
    return table.astype(int)


def review_links(scored: pd.DataFrame, linked: pd.DataFrame) -> set[frozenset]:
    """Pairs of customers (clusters) that a review pair connects."""
    cluster = linked.set_index("source_id")["cluster"]
    review = scored[scored["decision"] == REVIEW]
    return {frozenset((cluster[a], cluster[b]))
            for a, b in zip(review["left_source_id"], review["right_source_id"]) if cluster[a] != cluster[b]}


def missed_pairs(linked: pd.DataFrame, truth: pd.Series, links: set[frozenset],
                 distinctive: set[str]) -> pd.DataFrame:
    """Every pair of records that is one true customer but ended up in two customers, with ONE cause."""
    df = linked.assign(true_id=linked["source_id"].map(truth))
    split = df.groupby("true_id")["cluster"].transform("nunique") > 1
    rows = []
    for true_id, group in df[split].groupby("true_id"):
        for (_, a), (_, b) in combinations(group.iterrows(), 2):
            if a["cluster"] == b["cluster"]:
                continue
            if frozenset((a["cluster"], b["cluster"])) in links:
                cause = CAUSE_REVIEW
            elif pd.notna(a["phone"]) and pd.notna(b["phone"]):
                cause = CAUSE_PHONES_DIFFER
            elif a["name_key"] not in distinctive or b["name_key"] not in distinctive:
                cause = CAUSE_NO_EVIDENCE
            else:
                cause = CAUSE_NAMES_DIFFER
            rows.append({"true_id": true_id, "cause": cause,
                         "left_source_id": a["source_id"], "left_name": a["name"], "left_phone": a["phone"],
                         "right_source_id": b["source_id"], "right_name": b["name"], "right_phone": b["phone"]})
    return pd.DataFrame(rows, columns=["true_id", "cause", "left_source_id", "left_name", "left_phone",
                                       "right_source_id", "right_name", "right_phone"])


def false_merges(linked: pd.DataFrame, truth: pd.Series) -> pd.DataFrame:
    """Records of customers we built from two or more true customers."""
    df = linked.assign(true_id=linked["source_id"].map(truth))
    mixed = df.groupby("cluster")["true_id"].transform("nunique") > 1
    return df.loc[mixed, ["cluster", "true_id", "source_id", "name", "phone", "tax_id", "province"]] \
        .sort_values(["cluster", "true_id", "source_id"])


def if_reviewed(linked: pd.DataFrame, scored: pd.DataFrame, truth: pd.Series) -> dict[str, float]:
    """Scenario: a person works through the review queue and accepts only the true matches.

    Reported separately: it shows what the queue is worth, it is not what the pipeline does.
    """
    cluster = linked.set_index("source_id")["cluster"].to_dict()
    parent = {c: c for c in set(cluster.values())}

    def root(c):
        while parent[c] != c:
            c = parent[c]
        return c

    review = scored[scored["decision"] == REVIEW]
    for a, b in zip(review["left_source_id"], review["right_source_id"]):
        if truth[a] == truth[b]:
            parent[root(cluster[a])] = root(cluster[b])
    after = linked["source_id"].map(lambda s: root(cluster[s]))
    return pair_metrics(after, linked["source_id"].map(truth)) | {"customers": after.nunique()}


# ---------------------------------------------------------------------------
# 4. Putting it together
# ---------------------------------------------------------------------------

def load_truth() -> pd.Series:
    return pd.read_csv(TRUTH, **READ).set_index("source_id")["true_customer_id"]


def evaluate(raw: dict[str, pd.DataFrame], truth: pd.Series) -> dict:
    clean = standardise(raw).reset_index(drop=True)
    scored, linked = link(clean)
    distinctive = distinctive_names(clean)
    links = review_links(scored, linked)
    true_ids = linked["source_id"].map(truth)
    return {
        "scored": scored,
        "linked": linked,
        "metrics": pair_metrics(linked["cluster"], true_ids),
        "true customers": true_ids.nunique(),
        "estimate": estimate_count(linked, distinctive),
        "review": review_accuracy(scored, truth),
        "missed": missed_pairs(linked, truth, links, distinctive),
        "false merges": false_merges(linked, truth),
        "if reviewed": if_reviewed(linked, scored, truth),
    }


def scorecard(result: dict) -> pd.DataFrame:
    """Each Step 1 target against what we got."""
    m, truth_n = result["metrics"], result["true customers"]
    found = result["linked"]["cluster"].nunique()
    estimate = result["estimate"].attrs["estimate"]
    queue = int(result["review"].loc["total", "pairs"])
    rows = [
        ("pair precision", f">= {TARGETS['pair precision']}", round(m["precision"], 3),
         m["precision"] >= TARGETS["pair precision"]),
        ("pair recall", f">= {TARGETS['pair recall']}", round(m["recall"], 3),
         m["recall"] >= TARGETS["pair recall"]),
        ("customers found", f"{truth_n:,} +/- 2%", f"{found:,} ({found / truth_n - 1:+.1%})",
         abs(found / truth_n - 1) <= TARGETS["count error"]),
        ("customer count estimate (no answer key)", f"{truth_n:,} +/- 2%",
         f"{estimate:,} ({estimate / truth_n - 1:+.1%})", abs(estimate / truth_n - 1) <= TARGETS["count error"]),
        ("review queue size", f"<= {TARGETS['review queue size']} pairs", queue,
         queue <= TARGETS["review queue size"]),
    ]
    return pd.DataFrame(rows, columns=["metric", "target", "result", "met"])


def main() -> None:
    result = evaluate(load_raw(), load_truth())
    card = scorecard(result)
    missed = result["missed"]
    OUT.mkdir(parents=True, exist_ok=True)
    card.to_csv(OUT / "evaluation.csv", index=False, encoding="utf-8-sig")
    missed.to_csv(OUT / "missed_pairs.csv", index=False, encoding="utf-8-sig")

    pd.set_option("display.width", 120)
    print("Scorecard\n" + card.to_string(index=False))
    print("\nWhy true pairs were missed\n" + missed["cause"].value_counts().to_string())
    print(f"\nFalse merges: {result['false merges']['cluster'].nunique()} customers mix two true customers")
    r = result["if reviewed"]
    print(f"If the review queue were worked through: recall {r['recall']:.3f}, "
          f"precision {r['precision']:.3f}, customers {r['customers']:,}")
    print(f"\nWrote evaluation.csv and missed_pairs.csv to {OUT.relative_to(ROOT).as_posix()}/")


if __name__ == "__main__":
    main()
