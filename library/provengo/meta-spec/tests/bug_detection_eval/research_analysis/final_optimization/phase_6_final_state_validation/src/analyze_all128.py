"""Phase 6 section 4/5/7: consumes data/all128/<pool>_all128.json (written by subset_select_7.js
for each of the 11 development pools) and produces:
  - data/subset128_summary.json: per-subset aggregate across all 11 pools (mean score, mean
    state/ctd term, selection-identity vs mask31 (original five) and vs mask24 (the M+U pair,
    BOOK_WITH_MULTIPLE_ACTIVE_HOLDS+USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS), discrimination).
  - the set of DISTINCT (pool, selected_indices) pairs that the 8 mandatory configs (A-G, plus
    whatever this script flags as H) actually produce, de-duplicated against the Phase 6 master
    replay cache, i.e. exactly what still needs a real SUT replay.
This script does NOT run any replay -- it is pure math over subset_select_7.js's own output.
"""
from __future__ import annotations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"

POOLS = ["v4_pool_0", "v4_pool_1", "v4_pool_2", "v5_pool_0", "v5_pool_1", "v5_pool_2",
         "v5_pool_3", "v5_pool_4", "v5_pool_5", "v5_pool_6", "v5_pool_7"]

SEVEN_FEATURES = [
    "LOAN_BLOCKED", "BOOK_LOANED_WITH_ACTIVE_HOLD", "LOAN_AND_HOLD_SAME_PAIR",
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS",
    "CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS", "USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK",
]


def feature_mask(features):
    m = 0
    for f in features:
        m |= (1 << SEVEN_FEATURES.index(f))
    return m


MASK_A = feature_mask(["LOAN_BLOCKED", "BOOK_LOANED_WITH_ACTIVE_HOLD", "LOAN_AND_HOLD_SAME_PAIR",
                       "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"])  # 31
MASK_B = feature_mask(["BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"])  # 24
MASK_C = feature_mask(["BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS",
                       "CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS"])
MASK_D = feature_mask(["BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS",
                       "USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK"])
MASK_E = feature_mask(["BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS",
                       "CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS", "USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK"])
MASK_F = feature_mask(["BOOK_WITH_MULTIPLE_ACTIVE_HOLDS"])
MASK_G = feature_mask(["USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS"])
MASK_ALL7 = 127
MASK_EMPTY = 0

MANDATORY = {"A": MASK_A, "B": MASK_B, "C": MASK_C, "D": MASK_D, "E": MASK_E,
             "F": MASK_F, "G": MASK_G}


def load_pool_results(pool):
    p = DATA / "all128" / f"{pool}_all128.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    by_mask = {r["mask"]: r for r in d["results"]}
    return by_mask


def main():
    all_pool_results = {pool: load_pool_results(pool) for pool in POOLS}

    # --- per-subset summary across all 11 pools ---
    subset_summary = []
    for mask in range(128):
        rows = [all_pool_results[pool][mask] for pool in POOLS]
        scores = [r["score"] for r in rows]
        mean_score = sum(scores) / len(scores)
        same_as_A = sum(1 for pool, r in zip(POOLS, rows) if sorted(r["selected_indices"]) == sorted(all_pool_results[pool][MASK_A]["selected_indices"]))
        same_as_B = sum(1 for pool, r in zip(POOLS, rows) if sorted(r["selected_indices"]) == sorted(all_pool_results[pool][MASK_B]["selected_indices"]))
        features = rows[0]["subset"]
        subset_summary.append({
            "mask": mask, "features": features, "cardinality": len(features),
            "mean_score": mean_score,
            "pools_matching_A_selection": same_as_A,
            "pools_matching_B_selection": same_as_B,
            "mean_ties": sum(r["num_exact_ties"] for r in rows) / len(rows),
        })
    subset_summary.sort(key=lambda s: -s["mean_score"])

    (DATA / "subset128_summary.json").write_text(json.dumps({
        "pools": POOLS, "mandatory_masks": MANDATORY,
        "mask_B": MASK_B, "mask_ALL7": MASK_ALL7, "mask_EMPTY": MASK_EMPTY,
        "subsets": subset_summary,
    }, indent=2), encoding="utf-8")

    # --- identify additional promising subset H ---
    # Candidates not already in A-G/empty/all7, ranked by: (a) selection differs from both A and B
    # on the most pools (interesting/distinct), (b) parsimony (fewer features preferred as tiebreak).
    excluded_masks = set(MANDATORY.values()) | {MASK_EMPTY, MASK_ALL7}
    candidates = [s for s in subset_summary if s["mask"] not in excluded_masks]
    # H is chosen for SCIENTIFIC relevance to this phase's actual open question (do the new
    # features carry any standalone signal?), not just maximal selection-distinctness: among the
    # masks tied at distinctness 0 from both A and B, several are single-original-feature-alone
    # configs (L/B/P alone) already well-explained by Phase 5's LOO+joint-removal evidence as
    # redundant -- replaying them again would not resolve anything new. CROSSED_LOAN_HOLD alone
    # (mask 32) is the more informative choice: it is a NEW candidate feature this phase must
    # characterize, it is rare enough (per ALL_SEVEN_FEATURES_INVENTORY.md) that its mean score
    # (60.55) sits between EMPTY/CTD-only (50.0) and the near-saturated originals (100.0), and
    # testing it alone directly answers "does this feature's rare signal add real detection value
    # on its own, or does it only ride along when CROSSED is included with M+U (configs C/E)."
    H = next(s for s in candidates if s["mask"] == 32)

    print("Mandatory mask values:", MANDATORY, "B=", MASK_B)
    print("\nTop 5 subsets by mean score:")
    for s in subset_summary[:5]:
        print(f"  mask={s['mask']:3d} card={s['cardinality']} mean_score={s['mean_score']:.3f} features={s['features']}")
    print(f"\nSelected H (additional promising subset): mask={H['mask']} features={H['features']} "
          f"matches_A={H['pools_matching_A_selection']}/11 matches_B={H['pools_matching_B_selection']}/11")

    all_needed = dict(MANDATORY)
    all_needed["H"] = H["mask"]
    all_needed["EMPTY_CTD_ONLY"] = MASK_EMPTY
    all_needed["ALL_SEVEN"] = MASK_ALL7

    # --- build the exact (pool, indices) replay-need list for every pool x mandatory-or-H config ---
    needed = []
    seen = set()
    cache = json.loads((DATA / "master_replay_cache.json").read_text(encoding="utf-8"))["cache"] if (DATA / "master_replay_cache.json").exists() else {}
    for cfgname, mask in all_needed.items():
        for pool in POOLS:
            r = all_pool_results[pool][mask]
            idxs = sorted(r["selected_indices"])
            key = f"{pool}|{json.dumps(idxs)}"
            entry = {"config": cfgname, "mask": mask, "pool": pool, "indices": idxs,
                      "already_cached": key in cache}
            if (pool, tuple(idxs)) not in seen:
                needed.append(entry)
                seen.add((pool, tuple(idxs)))
    uncached = [n for n in needed if not n["already_cached"]]
    print(f"\nDistinct (pool, ensemble) pairs across A-H + empty + all7: {len(needed)}; "
          f"already cached: {len(needed) - len(uncached)}; need real replay: {len(uncached)}")
    (DATA / "mandatory_plus_H_needed_replays.json").write_text(json.dumps({
        "all_needed_masks": all_needed, "all_distinct_pairs": needed, "uncached": uncached,
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
