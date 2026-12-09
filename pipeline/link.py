"""Step 5: record linkage. Which records are the same customer?

Three stages:

1. Blocking: only compare records that share something (a phone, a tax ID, a name, or a
   province plus the start of a name). Comparing everything with everything would mean
   13.7 million pairs; blocking keeps the few that could possibly match.

2. Rules: each candidate pair gets ONE decision with a reason a person can read.

     MATCH   same tax ID
     MATCH   same phone, nothing contradicts it
     MATCH   same distinctive name, same province, phones do not contradict
     REVIEW  same distinctive name, province unknown on one side
     REVIEW  very similar distinctive name (typo), same province
     REVIEW  same phone or tax ID, but province or tax ID contradicts
     NO      everything else

   A name is "distinctive" only if it is not flagged common in Step 4 AND the whole
   dataset never shows it with two different phone numbers. 549 names fail that test:
   the data itself proves they belong to more than one person.

3. Clustering: records joined by MATCH pairs form one customer. Merges happen strongest
   evidence first (tax ID, then phone, then name), and a merge is refused if it would put
   two different tax IDs, or (for a name match) two different phones, into one customer.
   Without this guard, two companies with the same name can be chained together through
   a third record that matches each of them. Refused merges go to the review queue.

The answer key in data/truth/ is never read here.

Run:  python -m pipeline.link
"""
from __future__ import annotations

from itertools import combinations
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz

from pipeline.clean import CLEAN, ROOT, load_raw, standardise

OUT = ROOT / "data" / "output"

SIMILAR_NAME_MIN = 90        # rapidfuzz ratio (0-100) for "very similar", e.g. one typo
NAME_PREFIX_LEN = 2          # province + first letters of the name: catches typos later in the name
MAX_CLUSTER_SIZE = 5         # a customer is in at most 2 ERP + 2 POS + 1 LINE records

MATCH, REVIEW, NO = "match", "review", "no match"


# ---------------------------------------------------------------------------
# 1. Blocking
# ---------------------------------------------------------------------------
def distinctive_names(clean: pd.DataFrame) -> set[str]:
    """Names that could identify one customer: not common, never seen with two phones."""
    phones_per_name = clean.dropna(subset=["phone"]).groupby("name_key")["phone"].nunique()
    shared_by_phones = set(phones_per_name[phones_per_name >= 2].index)
    candidates = clean.loc[~clean["name_is_common"], "name_key"].dropna()
    return set(candidates) - shared_by_phones


def candidate_pairs(clean: pd.DataFrame, distinctive: set[str]) -> pd.DataFrame:
    """Pairs of row positions that share at least one blocking key, with the key(s) that found them."""
    df = clean.reset_index(drop=True)
    named = df[df["name_key"].isin(distinctive)]
    blocks = {
        "phone": df["phone"],
        "tax_id": df["tax_id"],
        "name": named["name_key"],
        "province+name start": named["province"] + "|" + named["name_key"].str[:NAME_PREFIX_LEN],
    }
    found: dict[tuple[int, int], list[str]] = {}
    for key_name, key in blocks.items():
        for _, idx in key.dropna().groupby(key.dropna()).groups.items():
            for a, b in combinations(sorted(idx), 2):
                found.setdefault((a, b), []).append(key_name)
    pairs = pd.DataFrame([(a, b, ", ".join(k)) for (a, b), k in found.items()],
                         columns=["left", "right", "found_by"])
    return pairs


# ---------------------------------------------------------------------------
# 2. Rules
# ---------------------------------------------------------------------------
def _agree(x, y) -> bool | None:
    """True if both present and equal, False if both present and different, None if unknown."""
    if pd.isna(x) or pd.isna(y):
        return None
    return x == y


def decide(left: pd.Series, right: pd.Series, distinctive: set[str]) -> tuple[str, str, float]:
    """Return (decision, reason, name similarity) for one pair of records."""
    tax = _agree(left["tax_id"], right["tax_id"])
    phone = _agree(left["phone"], right["phone"])
    province = _agree(left["province"], right["province"])
    both_distinctive = left["name_key"] in distinctive and right["name_key"] in distinctive
    similarity = fuzz.ratio(left["name_key"] or "", right["name_key"] or "")
    same_name = both_distinctive and left["name_key"] == right["name_key"]
    similar_name = both_distinctive and not same_name and similarity >= SIMILAR_NAME_MIN

    if tax is True:
        if province is False:
            return REVIEW, "same tax ID, different province", similarity
        return MATCH, "same tax ID", similarity
    if phone is True:
        if tax is False:
            return REVIEW, "same phone, different tax ID", similarity
        if province is False:
            return REVIEW, "same phone, different province", similarity
        return MATCH, "same phone", similarity
    if phone is False or tax is False:
        return NO, "phone or tax ID differs", similarity
    if same_name and province is True:
        return MATCH, "same distinctive name, same province", similarity
    if same_name and province is None:
        return REVIEW, "same distinctive name, province unknown", similarity
    if similar_name and province is True:
        return REVIEW, "similar distinctive name, same province", similarity
    return NO, "not enough evidence", similarity


def score_pairs(clean: pd.DataFrame, pairs: pd.DataFrame, distinctive: set[str]) -> pd.DataFrame:
    df = clean.reset_index(drop=True)
    rows = []
    for p in pairs.itertuples(index=False):
        decision, reason, similarity = decide(df.loc[p.left], df.loc[p.right], distinctive)
        rows.append((decision, reason, round(similarity)))
    scored = pairs.copy()
    scored[["decision", "reason", "name_similarity"]] = pd.DataFrame(
        rows, index=scored.index, columns=["decision", "reason", "name_similarity"])
    for side in ["left", "right"]:
        for col in ["source", "source_id", "name", "phone", "tax_id", "province"]:
            scored[f"{side}_{col}"] = df.loc[scored[side], col].to_numpy()
    return scored


# ---------------------------------------------------------------------------
# 3. Clustering, with a guard against chains
# ---------------------------------------------------------------------------
STRENGTH = {"same tax ID": 0, "same phone": 1}       # anything else (name evidence) comes last
CHAIN_REASON = "match refused: would join different {what} into one customer"


def cluster(clean: pd.DataFrame, scored: pd.DataFrame) -> tuple[list[int], pd.DataFrame]:
    """Merge MATCH pairs into customers, strongest evidence first, refusing conflicting merges.

    Returns a cluster number per row position, and the pairs with refused merges moved to REVIEW.
    """
    df = clean.reset_index(drop=True)
    parent = list(range(len(df)))
    tax_ids = [{t} if pd.notna(t) else set() for t in df["tax_id"]]
    phones = [{p} if pd.notna(p) else set() for p in df["phone"]]

    def root(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    scored = scored.copy()
    matches = scored[scored["decision"] == MATCH]
    order = matches["reason"].map(STRENGTH).fillna(len(STRENGTH)).sort_values(kind="stable").index
    for i in order:
        a, b = root(scored.at[i, "left"]), root(scored.at[i, "right"])
        if a == b:
            continue
        name_evidence = scored.at[i, "reason"] not in STRENGTH
        if len(tax_ids[a] | tax_ids[b]) > 1:
            scored.loc[i, ["decision", "reason"]] = [REVIEW, CHAIN_REASON.format(what="tax IDs")]
            continue
        if name_evidence and len(phones[a] | phones[b]) > 1:
            scored.loc[i, ["decision", "reason"]] = [REVIEW, CHAIN_REASON.format(what="phones")]
            continue
        keep, drop = min(a, b), max(a, b)
        parent[drop] = keep
        tax_ids[keep] |= tax_ids[drop]
        phones[keep] |= phones[drop]

    roots = [root(i) for i in range(len(df))]
    numbering = {r: n for n, r in enumerate(dict.fromkeys(roots))}
    return [numbering[r] for r in roots], scored


def link(clean: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (scored candidate pairs, records with a cluster number and cluster flags)."""
    clean = clean.reset_index(drop=True)
    distinctive = distinctive_names(clean)
    scored = score_pairs(clean, candidate_pairs(clean, distinctive), distinctive)
    clusters, scored = cluster(clean, scored)
    linked = clean.copy()
    linked["cluster"] = clusters
    size = linked.groupby("cluster")["source_id"].transform("count")
    tax_count = linked.groupby("cluster")["tax_id"].transform("nunique")
    linked["cluster_size"] = size
    linked["cluster_flag"] = ""
    linked.loc[size > MAX_CLUSTER_SIZE, "cluster_flag"] = f"larger than {MAX_CLUSTER_SIZE} records"
    linked.loc[tax_count > 1, "cluster_flag"] = "two or more tax IDs"
    return scored, linked


def summary(clean: pd.DataFrame, scored: pd.DataFrame, linked: pd.DataFrame) -> pd.Series:
    n = len(clean)
    return pd.Series({
        "records": n,
        "all possible pairs": n * (n - 1) // 2,
        "candidate pairs after blocking": len(scored),
        "pairs decided: match": int((scored["decision"] == MATCH).sum()),
        "pairs decided: review": int((scored["decision"] == REVIEW).sum()),
        "pairs decided: no match": int((scored["decision"] == NO).sum()),
        "customers (clusters)": linked["cluster"].nunique(),
        "flagged clusters": linked.loc[linked["cluster_flag"] != "", "cluster"].nunique(),
    })


def main() -> None:
    clean = standardise(load_raw())
    scored, linked = link(clean)
    OUT.mkdir(parents=True, exist_ok=True)
    scored.to_csv(OUT / "candidate_pairs.csv", index=False, encoding="utf-8-sig")
    scored[scored["decision"] == REVIEW].to_csv(OUT / "review_queue.csv", index=False, encoding="utf-8-sig")
    linked.to_csv(OUT / "linked_records.csv", index=False, encoding="utf-8-sig")
    print(summary(clean, scored, linked).to_string())
    print(f"\nWrote candidate_pairs.csv, review_queue.csv and linked_records.csv to "
          f"{OUT.relative_to(ROOT).as_posix()}/")


if __name__ == "__main__":
    main()
