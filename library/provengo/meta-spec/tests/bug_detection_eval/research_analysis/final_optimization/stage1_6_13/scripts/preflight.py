"""Cost the score-only results and freeze a queue only when the approved gate passes."""

import hashlib
import itertools
import json
import sys
from pathlib import Path

STAGE = Path(__file__).resolve().parents[1]
FO = STAGE.parent
DATA = STAGE / "data"
sys.path.insert(0, str(FO / "stage1_4_cache_infrastructure/scripts"))
from replay_cache import ReplayCache, canonical_key
from replay_protocol import EVALUATOR_VERSION, valid_result


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def compatible(pool_id, pool_hash, indices, key):
    # Read only the strict record at the content-addressed location.
    path = ReplayCache._record_path(key, pool_hash)
    try:
        record = read(path)
    except (OSError, ValueError):
        return False
    return (isinstance(record, dict) and record.get("pool_id") == pool_id
            and record.get("pool_content_hash") == pool_hash
            and valid_result(record, indices, reusable=True))


def main():
    score = read(DATA / "scores.json")
    population = read(DATA / "population_manifest.json")
    methods = [f"A{i}" for i in score["ids"]]
    by_pool = []
    for results, pool in zip(score["pools"], population["pools"], strict=True):
        pool_id, pool_hash = results["pool_id"], results["pool_sha256"]
        actual = hashlib.sha256((DATA / "pools" / pool["file"]).read_bytes()).hexdigest()
        if (pool_id, pool_hash) != (pool["pool_id"], actual):
            raise ValueError("Pool changed between scoring and preflight")
        aliases = {}
        ref = results["winners"]["A15"]["indices"]
        for arm in methods:
            indices = tuple(results["winners"][arm]["indices"])
            aliases.setdefault(indices, []).append(arm)
        identities = []
        for indices, arms in sorted(aliases.items()):
            key = canonical_key(pool_id, indices, EVALUATOR_VERSION)
            identities.append({"pool_id": pool_id, "pool_content_hash": pool_hash,
                               "indices": indices, "arms": arms, "key": key,
                               "compatible_cache_hit": compatible(pool_id, pool_hash, indices, key)})
        differing = [arm for arm in methods[1:] if results["winners"][arm]["indices"] != ref]
        by_pool.append({"pool_id": pool_id, "identities": identities, "differs_from_A15": differing})

    informative = {arm: sum(arm in pool["differs_from_A15"] for pool in by_pool)
                   for arm in methods[1:]}
    gate = all(count >= 8 for count in informative.values())
    chosen = ()
    if gate:
        useful = [pool for pool in by_pool if pool["differs_from_A15"]]
        subsets = (subset for n in range(8, len(useful) + 1) for subset in itertools.combinations(useful, n)
                   if all(sum(arm in pool["differs_from_A15"] for pool in subset) >= 8
                          for arm in methods[1:]))
        chosen = min(subsets, key=lambda subset: (
            sum(not item["compatible_cache_hit"] for pool in subset for item in pool["identities"]),
            len(subset), tuple(pool["pool_id"] for pool in subset),
        ))
    queue = [item for pool in chosen for item in pool["identities"]]
    identities = [item for pool in by_pool for item in pool["identities"]]
    if len({item["key"] for item in identities}) != len(identities):
        raise ValueError("Duplicate canonical key")
    result = {"evaluator_version": EVALUATOR_VERSION, "informative_pool_counts": informative,
              "gate_passed": gate, "all_distinct_keys": len(identities),
              "all_compatible_hits": sum(item["compatible_cache_hit"] for item in identities),
              "pool_inventory": by_pool, "proposed_queue": queue,
              "proposed_new_launches": sum(not item["compatible_cache_hit"] for item in queue)}
    with (DATA / "replay_preflight.json").open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2)
    print(json.dumps({k: v for k, v in result.items() if k not in ("pool_inventory", "proposed_queue")}))


if __name__ == "__main__":
    main()
