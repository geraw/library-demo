"""Stage 1.4.1 Section 1 + 2: the REAL integration of Stage 1.4's ReplayCache into the actual
research-layer evaluator entry point (evaluate_selected_ensemble_v4.py / evaluate_ensemble_full_v4),
plus the outer wall-clock timeout from Section 2.

This module is the one future experiment runners should call instead of invoking
evaluate_selected_ensemble_v4.py directly. It wraps the evaluator as a subprocess,
so a timeout can kill the full process tree
(the evaluator's own SUT child processes included), which an in-process call could not safely do.

Canonical key: pool_id | sorted(indices) | fault_inventory_version -- identical to Stage 1.4's
ReplayCache.canonical_key(), reused unmodified (imported, not re-implemented).
"""
from __future__ import annotations

import json
import hashlib
import sys
import time
from uuid import uuid4
from pathlib import Path
from typing import Any, Dict, List

HERE = Path(__file__).resolve().parent
STAGE14_SCRIPTS = HERE.parents[1] / "stage1_4_cache_infrastructure" / "scripts"
FULL15_SCRIPTS = HERE.parents[1] / "full_15_fault_reassessment" / "scripts"
sys.path.insert(0, str(STAGE14_SCRIPTS))
sys.path.insert(0, str(HERE))

from replay_cache import ReplayCache, canonical_key  # noqa: E402
from replay_protocol import EVALUATOR_VERSION, valid_diagnostics, valid_result  # noqa: E402
from timeout_runner import run_with_timeout  # noqa: E402

FAULT_INVENTORY_VERSION = EVALUATOR_VERSION
PYTHON_EXE = r"C:\Users\layan\AppData\Local\Programs\Python\Python314\python.exe"  # has flask+psutil
EVALUATOR_SCRIPT = str(FULL15_SCRIPTS / "evaluate_selected_ensemble_v4.py")

# Empirically derived in this session from 89 real historical full-ensemble evaluations across
# this entire research campaign (min=55.6s, mean=87.3s, stdev=26.6s, max=156.3s -- see Section 2
# of the final report for the query and full arithmetic). 600s = ~3.8x the observed max, ~6.9x
# the mean -- generous headroom for B3/B456-containing ensembles under-represented in that
# historical sample, while remaining far below the theoretical pathological worst case (a 5-trace
# ensemble with 80-REST-event traces and all 6 state-adjacent faults individually timing out on
# every one of their up to 60 bounded 5s HTTP calls, which would be ~24000s and was never observed
# even once in 89 real runs -- using that figure directly would be "arbitrarily excessive", not
# "empirically derived", per the brief's own instruction).
DEFAULT_TIMEOUT_S = 600.0

RUNS_DIR = HERE.parent / "data" / "preflight_runs"
HITMISS_LOG_PATH = RUNS_DIR / "hit_miss_log.jsonl"


def pool_content_hash(pool_path):
    with Path(pool_path).open("rb") as pool_file:
        return hashlib.file_digest(pool_file, "sha256").hexdigest()


def _log_event(event: Dict[str, Any]) -> None:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    with open(HITMISS_LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(event) + "\n")


def evaluate_with_cache(cache: ReplayCache, pool_path: str, pool_id: str, indices: List[int],
                         label: str = "", timeout_s: float = DEFAULT_TIMEOUT_S) -> Dict[str, Any]:
    """The real integrated path: cache lookup -> compatibility check -> (hit: return immediately)
    or (miss: lock -> evaluator subprocess -> validate result and cache if reusable -> release)."""
    if (not indices or any(type(index) is not int or index < 0 for index in indices)
            or len(set(indices)) != len(indices)):
        raise ValueError("Expected distinct, nonnegative integer trace indices")
    indices = sorted(indices)
    ck = canonical_key(pool_id, indices, FAULT_INVENTORY_VERSION)
    pool_hash = pool_content_hash(pool_path)

    hit = cache.get(pool_id, indices, FAULT_INVENTORY_VERSION, pool_content_hash=pool_hash)
    if hit is not None:
        _log_event({"t": time.time(), "key": ck, "result": "HIT", "source": hit.get("source")})
        out = dict(hit)
        out["cache_hit"] = True
        # Stage 1.4.2 follow-up fix: raw ReplayCache entries only carry status_by_fault (that is
        # all _load_later_campaigns() indexes), but every caller migrated onto this path (and the
        # original per-script output files) also expects "detected"/"applicable_evaluated" --
        # derive them here, identically to evaluate_ensemble_full_v4's own derivation, so a cache
        # HIT and a cache MISS/COMPLETED result are never shaped differently. Found by tracing
        # eval_phase9_retest.py's/run_ranking_comparison.py's real field usage before migrating
        # them, not assumed safe.
        sbf = out.get("status_by_fault") or {}
        out.setdefault("detected", sorted(f for f, v in sbf.items() if v == "DETECTED"))
        out.setdefault("applicable_evaluated", sorted(f for f, v in sbf.items() if v in ("DETECTED", "NOT_DETECTED")))
        out.setdefault("indices", sorted(indices))
        out.setdefault("label", label)
        return out

    _log_event({"t": time.time(), "key": ck, "result": "MISS"})

    if not cache.try_lock(pool_id, indices, FAULT_INVENTORY_VERSION):
        _log_event({"t": time.time(), "key": ck, "result": "BUSY_SKIPPED"})
        return {"pool_id": pool_id, "indices": sorted(indices), "cache_hit": False,
                "outcome": "BUSY", "reason": "another in-flight request already holds this key"}

    try:
        RUNS_DIR.mkdir(parents=True, exist_ok=True)
        run_tag = uuid4().hex
        select_path = RUNS_DIR / f"{run_tag}.select.json"
        out_path = RUNS_DIR / f"{run_tag}.out.json"
        select_path.write_text(json.dumps({"selected_indices": indices, "pool_id": pool_id}), encoding="utf-8")

        cmd = [PYTHON_EXE, EVALUATOR_SCRIPT, pool_path, str(select_path), label or run_tag, str(out_path)]
        tr = run_with_timeout(cmd, timeout_s=timeout_s)

        if tr.outcome == "TIMEOUT":
            _log_event({"t": time.time(), "key": ck, "result": "TIMEOUT", "elapsed_s": tr.elapsed_s,
                        "killed_pids": tr.killed_pids})
            # No silent partial success: an incomplete/killed run is never cached (ReplayCache.put()
            # would refuse it anyway via _is_complete_record, but we also never attempt to write
            # whatever partial out_path content might exist from a killed mid-write).
            return {"pool_id": pool_id, "indices": sorted(indices), "cache_hit": False,
                    "outcome": "TIMEOUT", "elapsed_s": tr.elapsed_s, "killed_pids": tr.killed_pids}

        if tr.outcome != "COMPLETED" or tr.returncode != 0 or not out_path.exists():
            _log_event({"t": time.time(), "key": ck, "result": "PROCESS_ERROR",
                        "returncode": tr.returncode, "stderr_tail": tr.stderr_tail})
            return {"pool_id": pool_id, "indices": sorted(indices), "cache_hit": False,
                    "outcome": "PROCESS_ERROR", "returncode": tr.returncode, "stderr_tail": tr.stderr_tail}

        try:
            result = json.loads(out_path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            result = None
        if (not valid_result(result, indices)
                or not valid_diagnostics(result, pool_id, indices)):
            _log_event({"t": time.time(), "key": ck, "result": "INCOMPLETE_RECORD_REJECTED"})
            return {"pool_id": pool_id, "indices": sorted(indices), "cache_hit": False,
                    "outcome": "INCOMPLETE_RECORD", "raw": result, "source": str(out_path)}

        if pool_content_hash(pool_path) != pool_hash:
            _log_event({"t": time.time(), "key": ck, "result": "POOL_CHANGED"})
            return {"pool_id": pool_id, "indices": indices, "cache_hit": False,
                    "outcome": "POOL_CHANGED", "source": str(out_path)}
        cached_ok = cache.put(pool_id, indices, FAULT_INVENTORY_VERSION, result,
                              source=str(out_path), pool_content_hash=pool_hash)
        _log_event({"t": time.time(), "key": ck,
                    "result": "STORED" if cached_ok else "UNRESOLVED", "source": str(out_path)})
        result["cache_hit"] = False
        result["outcome"] = "COMPLETED" if cached_ok else "UNRESOLVED"
        result["source"] = str(out_path)
        result["pool_content_hash"] = pool_hash
        return result
    finally:
        cache.release(pool_id, indices, FAULT_INVENTORY_VERSION)


if __name__ == "__main__":
    c = ReplayCache()
    pool_path, pool_id, indices_csv, label = sys.argv[1:5]
    out = evaluate_with_cache(c, pool_path, pool_id, [int(x) for x in indices_csv.split(",")], label)
    print(json.dumps(out, indent=2)[:3000])
