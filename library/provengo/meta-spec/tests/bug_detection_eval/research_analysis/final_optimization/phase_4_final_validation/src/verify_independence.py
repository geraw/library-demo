"""Phase 4 section 4: hash every trace in the 10 fresh pools (SHA-256 over canonicalized JSON,
first 16 hex chars, same convention as Phase 5's INDEPENDENT_POOL_GENERATION.md) and verify zero
overlap with each other and with the 11 development pools used in every prior phase."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parents[4]
P4_POOLS = Path(__file__).resolve().parents[1] / "data" / "pools_p4"
DEV_POOLS = [
    EVAL_DIR / "research_analysis/ranking_framework_v4/data/pools_v4/pool_0.json",
    EVAL_DIR / "research_analysis/ranking_framework_v4/data/pools_v4/pool_1.json",
    EVAL_DIR / "research_analysis/ranking_framework_v4/data/pools_v4/pool_2.json",
] + [
    EVAL_DIR / f"research_analysis/ranking_framework_v5/data/pools_v5/pool_{i}.json" for i in range(8)
]


def trace_hash(trace) -> str:
    return hashlib.sha256(json.dumps(trace, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def main():
    dev_hashes = set()
    for p in DEV_POOLS:
        if not p.exists():
            print(f"WARNING: dev pool missing: {p}")
            continue
        pool = json.loads(p.read_text(encoding="utf-8"))
        for t in pool:
            dev_hashes.add(trace_hash(t))
    print(f"Development pool trace hashes collected: {len(dev_hashes)}")

    fresh_hashes = {}
    all_fresh = []
    for i in range(10):
        p = P4_POOLS / f"pool_{i}.json"
        pool = json.loads(p.read_text(encoding="utf-8"))
        hs = [trace_hash(t) for t in pool]
        fresh_hashes[f"pool_{i}"] = hs
        all_fresh.extend(hs)
        print(f"pool_{i}: {len(hs)} traces, hashes (first 3): {hs[:3]}")

    dupes_vs_dev = [h for h in all_fresh if h in dev_hashes]
    from collections import Counter
    c = Counter(all_fresh)
    dupes_within_fresh = [h for h, n in c.items() if n > 1]

    print(f"\nTotal fresh traces: {len(all_fresh)}")
    print(f"Overlap with development pools: {len(dupes_vs_dev)} {dupes_vs_dev}")
    print(f"Duplicates within fresh pools: {len(dupes_within_fresh)} {dupes_within_fresh}")

    out = Path(__file__).resolve().parents[1] / "data" / "independence_verification.json"
    out.write_text(json.dumps({
        "fresh_pool_hashes": fresh_hashes,
        "dev_pool_hash_count": len(dev_hashes),
        "overlap_with_dev_pools": dupes_vs_dev,
        "duplicates_within_fresh_pools": dupes_within_fresh,
        "verified_independent": len(dupes_vs_dev) == 0 and len(dupes_within_fresh) == 0,
    }, indent=2), encoding="utf-8")
    print(f"\nVERIFIED_INDEPENDENT = {len(dupes_vs_dev) == 0 and len(dupes_within_fresh) == 0}")


if __name__ == "__main__":
    main()
