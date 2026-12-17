"""Stage 1.4.1 Sections 1/4/5: a resumable batch runner over the integrated cached_evaluate_v4
path. Demonstrates (and is used by the real operational tests for) items 9 and 10: completed
results survive interruption, and resumption does not repeat completed compatible work.

Append one JSON record per attempt. A success is resumable only when the
current pool hash matches and the strict cache still contains its result.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

HERE = Path(__file__).resolve().parent
STAGE14_SCRIPTS = HERE.parents[1] / "stage1_4_cache_infrastructure" / "scripts"
sys.path.insert(0, str(STAGE14_SCRIPTS))
sys.path.insert(0, str(HERE))

from replay_cache import ReplayCache, canonical_key  # noqa: E402
from cached_evaluate_v4 import evaluate_with_cache, FAULT_INVENTORY_VERSION, pool_content_hash  # noqa: E402


def _load_checkpoint_keys(checkpoint_path: Path) -> set:
    done = set()
    if checkpoint_path.exists():
        for line in checkpoint_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if (isinstance(rec, dict) and isinstance(rec.get("canonical_key"), str)
                    and isinstance(rec.get("pool_content_hash"), str)
                    and rec.get("outcome") in ("HIT", "COMPLETED")):
                done.add((rec["canonical_key"], rec["pool_content_hash"]))
    return done


def run_batch(manifest: List[Dict[str, Any]], checkpoint_path: Path, cache: ReplayCache) -> Dict[str, Any]:
    already_done = _load_checkpoint_keys(checkpoint_path)
    processed, skipped = 0, 0
    for req in manifest:
        ck = canonical_key(req["pool_id"], req["indices"], FAULT_INVENTORY_VERSION)
        pool_hash = pool_content_hash(req["pool_path"])
        if (ck, pool_hash) in already_done and cache.get(
            req["pool_id"], req["indices"], FAULT_INVENTORY_VERSION,
            pool_content_hash=pool_hash,
        ) is not None:
            skipped += 1
            continue
        result = evaluate_with_cache(cache, req["pool_path"], req["pool_id"], req["indices"],
                                      label=req.get("label", ""))
        outcome = "HIT" if result.get("cache_hit") else result.get("outcome", "UNKNOWN")
        with open(checkpoint_path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"canonical_key": ck, "outcome": outcome,
                                "pool_id": req["pool_id"], "indices": req["indices"],
                                "pool_content_hash": result.get("pool_content_hash"),
                                "source": result.get("source")}) + "\n")
        if outcome in ("HIT", "COMPLETED"):
            already_done.add((ck, result["pool_content_hash"]))
        processed += 1
    return {"processed_this_run": processed, "skipped_already_done": skipped,
            "total_in_manifest": len(manifest)}


if __name__ == "__main__":
    manifest_path, checkpoint_path = Path(sys.argv[1]), Path(sys.argv[2])
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    cache = ReplayCache()
    print(json.dumps(run_batch(manifest, checkpoint_path, cache), indent=2))
