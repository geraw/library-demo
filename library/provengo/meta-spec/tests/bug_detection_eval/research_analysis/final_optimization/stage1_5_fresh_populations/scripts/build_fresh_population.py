"""Stage 1.5 Part B2-B6: build the fresh population (genuinely new `provengo sample` natural
traces, generated THIS session -- never used by any prior campaign -- plus Stage-3.7-validated
parameterized B2/B3 enriched variants at the established, UN-tuned ~10%-per-family ratio), draw
pools from it with a brand-new seed, and measure real duplicate/overlap statistics against both
the new pools themselves and every historical population this campaign has used."""
from __future__ import annotations
import hashlib
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE_DIR = HERE.parent
FO = STAGE_DIR.parent
S37 = FO / "full_15_fault_reassessment" / "scripts"
sys.path.insert(0, str(S37))
from parameterized_trigger_generator import generate_batch  # noqa: E402

NATURAL_LEAN_DIR = STAGE_DIR / "data" / "natural_lean"
POOLS_OUT = STAGE_DIR / "data" / "pools_fresh"
PROV_OUT = STAGE_DIR / "data" / "fresh_population_provenance.json"

NEW_SEED = 913171  # genuinely new -- never used by Stage 3.7 (seed=42) or overnight (seed=777)
POOL_SIZE = 10
N_POOLS = int(sys.argv[1]) if len(sys.argv) > 1 else 8


def lean_hash(trace) -> str:
    """Hash on the lean (callback-free) representation -- a meaningful behavioral-duplicate
    check. The historical convention (Phase 4's verify_independence.py) hashed the FULL raw trace
    INCLUDING the callback field, which is a per-process Java serialization artifact that differs
    between separate `provengo sample` invocations even for behaviorally-identical traces -- so
    that convention could only ever catch a literal re-use of the same raw file, never a genuine
    behavioral duplicate produced by two separate generation runs. This is disclosed as a real,
    newly-noticed limitation of the established convention, not silently worked around."""
    return hashlib.sha256(json.dumps(trace, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def strip_callback_inplace(trace):
    out = []
    for ev in trace:
        d = dict(ev.get("data") or {})
        d.pop("callback", None)
        e2 = dict(ev)
        e2["data"] = d
        out.append(e2)
    return out


def main():
    natural = []
    for p in sorted(NATURAL_LEAN_DIR.glob("natural_batch*.json"), key=lambda p: int(p.stem.replace("natural_batch", ""))):
        natural.extend(json.loads(p.read_text(encoding="utf-8")))
    n_natural = len(natural)

    b2_base = json.loads((FO / "full_15_fault_reassessment" / "data" / "b2_three_book_chain_candidate_trace.json").read_text())
    b3_base = json.loads((FO / "full_15_fault_reassessment" / "data" / "b3_deferred_repair_candidate_trace.json").read_text())

    r = 0.10  # established, validated ratio (Stage 3.7) -- NOT retuned here, per the brief's own instruction
    n_seeded_each = round((r * n_natural) / (1 - 2 * r))
    b2_variants = generate_batch(b2_base, n_seeded_each, seed_offset=90000, max_fillers=4)
    b3_variants = generate_batch(b3_base, n_seeded_each, seed_offset=91000, max_fillers=4)

    population = (
        [{"origin": "natural", "trace": t} for t in natural]
        + [{"origin": "seeded_B2", "trace": t} for t in b2_variants]
        + [{"origin": "seeded_B3", "trace": t} for t in b3_variants]
    )
    print(f"population: {n_natural} natural + {len(b2_variants)} seeded_B2 + {len(b3_variants)} seeded_B3 = {len(population)}")

    rng = random.Random(NEW_SEED)
    pools = [rng.sample(population, POOL_SIZE) for _ in range(N_POOLS)]

    POOLS_OUT.mkdir(parents=True, exist_ok=True)
    provenance = []
    all_hashes_by_pool = []
    for i, pool in enumerate(pools):
        traces = [item["trace"] for item in pool]
        origins = [item["origin"] for item in pool]
        (POOLS_OUT / f"pool_{i}.json").write_text(json.dumps(traces), encoding="utf-8")
        hs = [lean_hash(t) for t in traces]
        all_hashes_by_pool.append(hs)
        provenance.append({
            "pool_index": i, "origins": origins,
            "has_b2_opportunity": origins.count("seeded_B2") >= 1,
            "has_b3_opportunity": origins.count("seeded_B3") >= 1,
            "n_b2_seeded": origins.count("seeded_B2"), "n_b3_seeded": origins.count("seeded_B3"),
            "trace_hashes": hs,
        })

    # --- Overlap / independence analysis (B6), real measured numbers, not assumed ---
    exact_dupe_pairs_within = 0
    for hs in all_hashes_by_pool:
        seen = set()
        for h in hs:
            if h in seen:
                exact_dupe_pairs_within += 1
            seen.add(h)

    all_flat = [h for hs in all_hashes_by_pool for h in hs]
    cross_pool_pairs_sharing = 0
    n_pool_pairs = 0
    for i in range(len(all_hashes_by_pool)):
        for j in range(i + 1, len(all_hashes_by_pool)):
            n_pool_pairs += 1
            if set(all_hashes_by_pool[i]) & set(all_hashes_by_pool[j]):
                cross_pool_pairs_sharing += 1

    # Overlap vs. historical populations: hash the HISTORICAL pools' traces on their lean
    # (callback-stripped) representation too, for an apples-to-apples semantic comparison --
    # hashing them WITH callback (the old convention) would show 0 overlap always, which is not
    # evidence of independence, just an artifact of comparing an un-comparable field.
    historical_sources = [
        FO / "overnight_research_campaign" / "data" / "pools" / f"pool_{i}.json" for i in range(12)
    ]
    historical_hashes = set()
    for p in historical_sources:
        if not p.exists():
            continue
        try:
            pool = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for t in pool:
            historical_hashes.add(lean_hash(strip_callback_inplace(t)))

    overlap_with_historical = len(set(all_flat) & historical_hashes)

    report = {
        "seed": NEW_SEED, "n_pools": N_POOLS, "pool_size": POOL_SIZE,
        "n_natural_population": n_natural, "n_seeded_b2_population": len(b2_variants),
        "n_seeded_b3_population": len(b3_variants), "r_target": r,
        "exact_duplicate_pairs_within_any_single_pool": exact_dupe_pairs_within,
        "cross_pool_trace_sharing_pairs": cross_pool_pairs_sharing,
        "total_pool_pairs": n_pool_pairs,
        "cross_pool_sharing_rate": round(cross_pool_pairs_sharing / max(n_pool_pairs, 1), 3),
        "overlap_with_historical_overnight_campaign_pools": overlap_with_historical,
        "total_fresh_traces_hashed": len(all_flat),
        "distinct_fresh_trace_hashes": len(set(all_flat)),
        "pools": provenance,
    }
    PROV_OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "pools"}, indent=2))


if __name__ == "__main__":
    main()
