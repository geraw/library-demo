"""Freeze and execute the approved development matrix with a durable launch cap."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

STAGE = Path(__file__).resolve().parents[1]
FO = STAGE.parent
FRESH = FO / "stage1_5_fresh_populations"
DATA = STAGE / "data"
MANIFEST = DATA / "manifest.json"
JOURNAL = DATA / "attempts.jsonl"
CAP = 120

sys.path.insert(0, str(FO / "stage1_4_1_operational_readiness/scripts"))
sys.path.insert(0, str(FO / "full_15_fault_reassessment/scripts"))
import cached_evaluate_v4 as wrapper
from reconstruct_original5_from_rest import reconstruct
from replay_cache import ReplayCache, canonical_key
from replay_protocol import EVALUATOR_VERSION, FAULT_IDS


def read(file):
    return json.loads(file.read_text(encoding="utf-8"))


def file_hash(path):
    return wrapper.pool_content_hash(path)


def trace_hash(trace):
    return hashlib.sha256(json.dumps(trace, sort_keys=True).encode()).hexdigest()[:16]


def freeze():
    if MANIFEST.exists():
        raise SystemExit("Existing frozen manifest: use execute or inspect it.")
    branch = subprocess.check_output(
        ["git", "--no-optional-locks", "-c", "safe.directory=" + FO.parents[6].as_posix(),
         "branch", "--show-current"], cwd=FO, text=True
    ).strip()
    if branch != "ranking-framework-improvements":
        raise RuntimeError("Unexpected branch: " + branch)
    provenance_file = FRESH / "data/fresh_population_provenance.json"
    provenance = read(provenance_file)
    if provenance["seed"] != 913171 or provenance["n_pools"] != 8:
        raise RuntimeError("Unexpected population")
    script = Path(__file__).with_name("select.js")
    inputs = [Path(__file__), script, provenance_file, FO.parents[3] / "ensemble-code.js",
              Path(wrapper.EVALUATOR_SCRIPT), Path(wrapper.__file__)]
    for directory in (
        FO / "stage1_4_cache_infrastructure/scripts",
        FO / "stage1_4_1_operational_readiness/scripts",
        FO / "full_15_fault_reassessment/scripts",
        FO.parent / "ranking_framework_v2/src",
        FO.parent / "ranking_framework_v3/src",
        FO.parent / "ranking_framework_v4/src",
        FO.parents[1] / "doctoral_sut_copies",
        FO.parents[1] / "feature-mutants-v001",
        FO.parents[1] / "mutants-v003",
        FO.parents[1] / "ranking_pilot_3fault/scripts",
        FO.parents[2] / "mutation_pilot",
    ):
        inputs.extend(directory.glob("*.py"))
    inputs.extend([FO.parents[1] / "sut_launcher.py", FO.parents[1] / "fault_oracles.py",
                   FO.parents[1] / "real_fault_detection_sprint/src/seven_feature_evaluator.js",
                   FO / "phase_9_advanced_state_implementation/src/advanced_feature_evaluator.js",
                   FRESH / "data/selections/pool_0/summary.json"])
    for p in range(8):
        pool = FRESH / f"data/pools_fresh/pool_{p}.json"
        orig = FRESH / f"data/extraction/orig5_pool_{p}.json"
        other = FRESH / f"data/extraction/other7ctd_pool_{p}.json"
        traces = read(pool)
        if [trace_hash(trace) for trace in traces] != provenance["pools"][p]["trace_hashes"]:
            raise RuntimeError(f"Trace provenance mismatch in {pool}")
        saved = read(orig)["per_trace"]
        if len(saved) != 10 or any(reconstruct(trace)[0] != row["original5"]
                                  for trace, row in zip(traces, saved, strict=True)):
            raise RuntimeError(f"Original-feature extraction mismatch in {pool}")
        inputs.extend([pool, orig, other])
    hashes = {str(path): file_hash(path) for path in dict.fromkeys(inputs)}
    matrix = json.loads(subprocess.check_output(["node", str(script)], encoding="utf-8"))
    requests = {}
    for arm in sorted(matrix["arms"], key=lambda item: (item["tier"], item["id"])):
        for pool in matrix["pools"]:
            p = pool["index"]
            selected = pool["selections"][arm["id"]-1]["indices"]
            pool_id = f"pool_{p}_fresh_stage15_seed913171"
            pool_path = str(FRESH / f"data/pools_fresh/pool_{p}.json")
            key = canonical_key(pool_id, selected, EVALUATOR_VERSION)
            request = requests.setdefault(key, {
                "tier": arm["tier"], "pool": p, "pool_id": pool_id, "pool_path": pool_path,
                "pool_hash": hashes[pool_path], "indices": selected, "arms": [],
            })
            request["arms"].append(arm["id"])
            pool["selections"][arm["id"]-1]["key"] = key
    manifest = {"matrix": matrix, "requests": requests, "inputs": hashes,
                "version": EVALUATOR_VERSION, "cap": CAP}
    DATA.mkdir(parents=True, exist_ok=True)
    with MANIFEST.open("x", encoding="utf-8") as output:
        json.dump(manifest, output, indent=2)
    print("FROZEN", Counter(item["tier"] for item in requests.values()), flush=True)


def events():
    if not JOURNAL.exists():
        return []
    return [json.loads(line) for line in JOURNAL.read_text(encoding="utf-8").splitlines() if line.strip()]


def append(event):
    with JOURNAL.open("a", encoding="utf-8") as out:
        out.write(json.dumps({"time": time.time(), **event}) + "\n")
        out.flush()
        os.fsync(out.fileno())


def execute():
    manifest = read(MANIFEST)
    if manifest["version"] != EVALUATOR_VERSION or manifest["cap"] != CAP:
        raise RuntimeError("Manifest protocol mismatch")
    for path, expected in manifest["inputs"].items():
        if file_hash(path) != expected:
            raise RuntimeError("Frozen input changed: " + path)
    # Use one live writer. A crashed writer leaves the lock as a deliberate
    # stop for operator reconciliation of any unfinished launch.
    with (DATA / "executor.lock").open("x") as lock:
        lock.write(str(os.getpid()))
    try:
        run_frozen(manifest)
    finally:
        (DATA / "executor.lock").unlink()


def run_frozen(manifest):
    journal = events()
    if any(item["type"] == "STOP" for item in journal):
        raise SystemExit("Frozen execution already stopped. Inspect the journal.")
    completed = {item["key"] for item in journal if item["type"] == "RESULT"}
    launched = {item["key"] for item in journal if item["type"] == "LAUNCH"}
    if launched - completed:
        raise RuntimeError("Unreconciled launch in journal; do not relaunch.")
    used = sum(item["type"] == "LAUNCH" for item in journal)
    cache = ReplayCache()
    launch = wrapper.run_with_timeout
    requests = manifest["requests"]
    for tier in range(1, 5):
        pending = [(key, req) for key, req in requests.items()
                   if req["tier"] == tier and key not in completed]
        required = sum(cache.get(req["pool_id"], req["indices"], EVALUATOR_VERSION,
                                 pool_content_hash=req["pool_hash"]) is None for _, req in pending)
        if required > CAP-used:
            append({"type":"STOP", "reason":"BLOCK_EXCEEDS_CAP", "tier":tier,
                    "required":required, "remaining":CAP-used})
            print(f"STOP tier={tier} required={required} remaining={CAP-used}", flush=True)
            return
        if pending:
            print(f"BLOCK {tier}: {len(pending)} keys, {required} expected launches", flush=True)
        for key, req in pending:
            if file_hash(req["pool_path"]) != req["pool_hash"]:
                raise RuntimeError("Frozen pool changed")

            def budgeted(cmd, timeout_s):
                nonlocal used
                if used >= CAP:
                    raise RuntimeError("Launch cap")
                used += 1
                append({"type":"LAUNCH", "key":key, "tier":tier, "number":used,
                        "output_path":cmd[-1]})
                return launch(cmd, timeout_s)

            wrapper.run_with_timeout = budgeted
            start = time.monotonic()
            result = wrapper.evaluate_with_cache(cache, req["pool_path"], req["pool_id"], req["indices"],
                                                 label=f"stage16_{req['pool']}_{req['arms'][0]}")
            elapsed = round(time.monotonic()-start, 3)
            # No retry on a scientific result, timeout, or an unclassified
            # process error. An unresolved outcome remains part of the record.
            outcome = "HIT" if result.get("cache_hit") else result["outcome"]
            if outcome == "BUSY":
                append({"type":"STOP","reason":"EXTERNAL_BUSY","key":key,"remaining":CAP-used})
                return
            statuses = result.get("status_by_fault")
            if statuses is None:
                statuses = {fault: ("NOT_APPLICABLE" if fault == "C2" else "NOT_EVALUATED")
                            for fault in sorted(FAULT_IDS)}
            append({"type":"RESULT", "key":key, "tier":tier, "outcome":outcome, "result":result,
                    "status_by_fault":statuses, "wall_seconds":elapsed})
            print(f"{used}/{CAP} tier={tier} pool={req['pool']} arms={req['arms']} "
                  f"{outcome} {elapsed:.1f}s", flush=True)
    append({"type":"STOP", "reason":"MATRIX_COMPLETE", "remaining":CAP-used,
            "disk_free_bytes":shutil.disk_usage(DATA).free})


if __name__ == "__main__":
    {"freeze":freeze, "execute":execute}[sys.argv[1]]()
