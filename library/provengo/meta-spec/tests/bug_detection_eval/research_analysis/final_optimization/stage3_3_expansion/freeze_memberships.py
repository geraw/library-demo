import hashlib
import itertools
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def freeze():
    rng = random.Random(3305)
    histories = ROOT / "stage1_6_13/data"
    pools = []
    for m in read(histories / "population_manifest.json")["pools"]:
        tuples = list(itertools.combinations(range(10), 5))
        pools.append({"id": m["pool_id"], "path": str(histories / "pools" / m["file"]),
                      "sha256": m["pool_sha256"], "provenance": m["trace_provenance"],
                      "candidate_memberships": sorted(rng.sample(tuples, 64)),
                      "cohort": "stage1_6_13", "eligible": 10})
    for cohort in ("stage2_9", "stage3_0_replication"):
        artifact = ROOT / cohort / "data/frozen_pools.json"
        for pool in read(artifact)["pools"]:
            # Both manifests describe natural-only sampler acquisitions. Their
            # provenance rows record the batch and depth instead of an origin.
            provenance = [dict(origin="natural", **row) if "origin" not in row else row
                          for row in pool["provenance"]]
            pools.append({**pool, "cohort": cohort, "provenance": provenance})
    for pool in pools:
        content = Path(pool["path"])
        assert hashlib.sha256(content.read_bytes()).hexdigest() == pool["sha256"]
        assert len(read(content)) == pool["eligible"] == len(pool["provenance"])
        assert all(r["origin"] == "natural" and not r["reasons"] for r in pool["provenance"])
        choices = pool["candidate_memberships"]
        assert len({tuple(x) for x in choices}) == len(choices)
        assert all(list(x) == sorted(set(x)) and len(x) == 5 and 0 <= x[0] < x[-1] < pool["eligible"]
                   for x in choices)
    with (HERE / "frozen_memberships.json").open("x", encoding="utf-8") as f:
        json.dump({"historical_seed": 3305, "pools": pools}, f, indent=2)


if __name__ == "__main__":
    freeze()

