"""Stage 1.5 Part B7/B8: real descriptive statistics only -- occurrence rate, trace coverage,
co-occurrence, saturation, discrimination, natural-vs-enriched differences. NO retention or
elimination decision is made here (explicitly out of scope for Stage 1.5)."""
import itertools
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent

ALL_12 = [
    "LOAN_BLOCKED", "BOOK_LOANED_WITH_ACTIVE_HOLD", "LOAN_AND_HOLD_SAME_PAIR",
    "BOOK_WITH_MULTIPLE_ACTIVE_HOLDS", "USER_LOAN_PLUS_HOLD_DIFFERENT_BOOKS",
    "CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS", "USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK",
    "DELETE_BLOCKED_BY_BOTH_LOAN_AND_HOLD", "USER_WITH_MULTIPLE_ACTIVE_HOLDS_DIFFERENT_BOOKS",
    "HOLD_CREATED_WHILE_BOOK_ON_LOAN", "HOLD_CREATED_WHILE_BOOK_AVAILABLE_THEN_LATER_LOANED",
    "ENTITY_DELETE_SUCCEEDS_IMMEDIATELY_AFTER_LAST_BLOCKING_RELATION_REMOVED_STRICT",
]


def load_pool_features(pi):
    orig5 = json.loads((STAGE / "data" / "extraction" / f"orig5_pool_{pi}.json").read_text())["per_trace"]
    other = json.loads((STAGE / "data" / "extraction" / f"other7ctd_pool_{pi}.json").read_text())["per_trace"]
    prov = json.loads((STAGE / "data" / "fresh_population_provenance.json").read_text())
    origins = prov["pools"][pi]["origins"]
    rows = []
    for ti in range(len(orig5)):
        row = dict(orig5[ti]["original5"])
        row["CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS"] = other[ti]["two_additional_features"]["CROSSED_LOAN_HOLD_TWO_USERS_TWO_BOOKS"]
        row["USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK"] = other[ti]["two_additional_features"]["USER_RELOANS_AFTER_RETURN_DIFFERENT_BOOK"]
        row.update(other[ti]["advanced_features"])
        row["_origin"] = origins[ti]
        row["_ctd_hit_count"] = other[ti]["ctd_units_hit_count"]
        rows.append(row)
    return rows


def main():
    all_rows = []
    for pi in range(8):
        all_rows.extend(load_pool_features(pi))
    n = len(all_rows)
    natural_rows = [r for r in all_rows if r["_origin"] == "natural"]
    enriched_rows = [r for r in all_rows if r["_origin"] != "natural"]

    occurrence = {f: sum(1 for r in all_rows if r.get(f)) for f in ALL_12}
    occurrence_rate = {f: round(occurrence[f] / n, 3) for f in ALL_12}
    natural_rate = {f: round(sum(1 for r in natural_rows if r.get(f)) / max(len(natural_rows), 1), 3) for f in ALL_12}
    enriched_rate = {f: round(sum(1 for r in enriched_rows if r.get(f)) / max(len(enriched_rows), 1), 3) for f in ALL_12}

    # Pool-level coverage: for each pool, which features are hit by >=1 trace in that pool
    pool_coverage = {f: 0 for f in ALL_12}
    for pi in range(8):
        rows = load_pool_features(pi)
        for f in ALL_12:
            if any(r.get(f) for r in rows):
                pool_coverage[f] += 1

    # Saturation: features present in ALL 8 pools (pool_coverage==8) vs never (==0)
    saturated = [f for f in ALL_12 if pool_coverage[f] == 8]
    unreachable_this_population = [f for f in ALL_12 if pool_coverage[f] == 0]

    # Pairwise co-occurrence (phi-like simple correlation count: both true / either true)
    co_occurrence = {}
    for f1, f2 in itertools.combinations(ALL_12, 2):
        both = sum(1 for r in all_rows if r.get(f1) and r.get(f2))
        either = sum(1 for r in all_rows if r.get(f1) or r.get(f2))
        if either > 0:
            co_occurrence[f"{f1}|{f2}"] = round(both / either, 3)

    top_cooccur = sorted(co_occurrence.items(), key=lambda kv: -kv[1])[:5]

    ctd_counts = [r["_ctd_hit_count"] for r in all_rows]

    report = {
        "n_pools": 8, "n_traces_total": n,
        "n_natural_traces": len(natural_rows), "n_enriched_traces": len(enriched_rows),
        "occurrence_rate_all": occurrence_rate,
        "occurrence_rate_natural_only": natural_rate,
        "occurrence_rate_enriched_only": enriched_rate,
        "pool_level_coverage_out_of_8": pool_coverage,
        "saturated_in_all_8_pools": saturated,
        "unreachable_in_this_population": unreachable_this_population,
        "top_5_pairwise_cooccurrence_jaccard": top_cooccur,
        "ctd_units_hit_per_trace_min_mean_max": [min(ctd_counts), round(sum(ctd_counts) / len(ctd_counts), 2), max(ctd_counts)],
    }
    (STAGE / "data" / "descriptive_stats.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
