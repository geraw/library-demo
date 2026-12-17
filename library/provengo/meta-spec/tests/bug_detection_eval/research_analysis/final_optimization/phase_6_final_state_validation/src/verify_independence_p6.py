"""Phase 6 section 8: hash every trace in the 15 fresh Phase-6 pools (SHA-256 over canonicalized
JSON, first 16 hex chars, same convention as Phase 4/5) and verify zero overlap with each other
AND with all 21 prior pools (11 development + 10 Phase-4 fresh) already used anywhere in this
campaign. None of those 21 may count as fresh independent evidence for Phase 6's validation."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parents[4]
P6_POOLS = Path(__file__).resolve().parents[1] / "data" / "pools_p6"
PRIOR_POOLS = [
    EVAL_DIR / "research_analysis/ranking_framework_v4/data/pools_v4/pool_0.json",
    EVAL_DIR / "research_analysis/ranking_framework_v4/data/pools_v4/pool_1.json",
    EVAL_DIR / "research_analysis/ranking_framework_v4/data/pools_v4/pool_2.json",
] + [
    EVAL_DIR / f"research_analysis/ranking_framework_v5/data/pools_v5/pool_{i}.json" for i in range(8)
] + [
    EVAL_DIR / f"research_analysis/final_optimization/phase_4_final_validation/data/pools_p4/pool_{i}.json" for i in range(10)
]
N_FRESH = 15


def trace_hash(trace) -> str:
    return hashlib.sha256(json.dumps(trace, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def main():
    prior_hashes = set()
    missing = []
    for p in PRIOR_POOLS:
        if not p.exists():
            missing.append(str(p))
            continue
        pool = json.loads(p.read_text(encoding="utf-8"))
        for t in pool:
            prior_hashes.add(trace_hash(t))
    print(f"Prior-pool trace hashes collected: {len(prior_hashes)} (from {len(PRIOR_POOLS) - len(missing)}/{len(PRIOR_POOLS)} pool files)")
    if missing:
        print("MISSING prior pool files:", missing)

    fresh_hashes = {}
    all_fresh = []
    for i in range(N_FRESH):
        p = P6_POOLS / f"pool_{i}.json"
        if not p.exists():
            print(f"WARNING: fresh pool missing: {p}")
            continue
        pool = json.loads(p.read_text(encoding="utf-8"))
        hs = [trace_hash(t) for t in pool]
        fresh_hashes[f"pool_{i}"] = hs
        all_fresh.extend(hs)
        print(f"pool_{i}: {len(hs)} traces, hashes (first 3): {hs[:3]}")

    dupes_vs_prior = [h for h in all_fresh if h in prior_hashes]
    from collections import Counter
    c = Counter(all_fresh)
    dupes_within_fresh = [h for h, n in c.items() if n > 1]

    print(f"\nTotal fresh traces: {len(all_fresh)}")
    print(f"Overlap with 21 prior pools: {len(dupes_vs_prior)} {dupes_vs_prior}")
    print(f"Duplicates within fresh pools: {len(dupes_within_fresh)} {dupes_within_fresh}")

    out = Path(__file__).resolve().parents[1] / "data" / "independence_verification_p6.json"
    out.write_text(json.dumps({
        "fresh_pool_hashes": fresh_hashes,
        "prior_pool_hash_count": len(prior_hashes),
        "prior_pools_checked": [str(p) for p in PRIOR_POOLS],
        "missing_prior_pools": missing,
        "overlap_with_prior_pools": dupes_vs_prior,
        "duplicates_within_fresh_pools": dupes_within_fresh,
        "verified_independent": len(dupes_vs_prior) == 0 and len(dupes_within_fresh) == 0 and not missing,
    }, indent=2), encoding="utf-8")
    print(f"\nVERIFIED_INDEPENDENT = {len(dupes_vs_prior) == 0 and len(dupes_within_fresh) == 0 and not missing}")


if __name__ == "__main__":
    main()
