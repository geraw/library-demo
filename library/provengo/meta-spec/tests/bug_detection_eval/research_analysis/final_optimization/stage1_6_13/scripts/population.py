"""Index archived traces and assemble natural pools without invoking an evaluator."""

import collections
import contextlib
import hashlib
import io
import json
import mmap
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import orjson

STAGE = Path(__file__).resolve().parents[1]
FO = STAGE.parent
ROOT = FO.parents[3].parent
DATA = STAGE / "data"
INDEX = DATA / "historical_trace_index.json"
FAILURE_HASHES = {"5225bd75a5b5fb4b", "dadb7adb56b8634c",
                  "0613999637967818", "c3aa44d82f825fa0"}
SERIALIZED_OBJECT = re.compile(rb'"object"\s*:\s*"rO0AB')


def load_trace_file(path):
    """Discard Java serialization while reading; the original file stays intact."""
    if path.stat().st_size < 4_000_000:
        return orjson.loads(path.read_bytes())
    with path.open("rb") as source, mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as raw:
        parts = []
        start = 0
        while match := SERIALIZED_OBJECT.search(raw, start):
            end = raw.find(b'"', match.end())
            if end < 0:
                raise ValueError("Unterminated Java serialization string")
            parts.append(raw[start:match.end() - 5])
            start = end
        parts.append(raw[start:])
        return orjson.loads(b"".join(parts))


def lean_trace(trace):
    return [{**event, "data": {k: v for k, v in event["data"].items() if k != "callback"}}
            for event in trace]


def trace_hash(trace):
    return hashlib.sha256(json.dumps(trace, sort_keys=True).encode()).hexdigest()[:16]


def semantic_hash(trace):
    """Hash ordered model events, dropping the transport origin and runtime envelope."""
    modeled = []
    for event in trace:
        data = {k: v for k, v in event["data"].items() if k != "callback"}
        if data.get("lib") == "REST":
            if isinstance(data.get("url"), str):
                url = urlsplit(data["url"])
                data["url"] = url.path + (("?" + url.query) if url.query else "")
            if isinstance(data.get("body"), str):
                try:
                    data["body"] = json.loads(data["body"])
                except ValueError:
                    pass
            if isinstance(data.get("headers"), dict):
                data["headers"] = {k.lower(): v for k, v in data["headers"].items()}
        modeled.append(data)
    return hashlib.sha256(orjson.dumps(modeled, option=orjson.OPT_SORT_KEYS)).hexdigest()


def traces_in(value, location="$"):
    if isinstance(value, list):
        if value and all(isinstance(e, dict) and isinstance(e.get("data"), dict)
                         and "lib" in e["data"] for e in value):
            yield location, value
        else:
            for index, entry in enumerate(value):
                if isinstance(entry, (list, dict)):
                    yield from traces_in(entry, f"{location}[{index}]")
    elif isinstance(value, dict):
        for key, entry in value.items():
            if isinstance(entry, (list, dict)):
                yield from traces_in(entry, f"{location}.{key}")


def save(path, value):
    with path.open("xb") as output:
        output.write(orjson.dumps(value, option=orjson.OPT_INDENT_2))


def index_history():
    paths = sorted(p for p in ROOT.rglob("*.json") if STAGE not in p.parents)
    counts = collections.Counter()
    history = {}
    failures = []
    for path in paths:
        relative = path.relative_to(ROOT).as_posix()
        counts["files"] += 1
        if path.stat().st_size == 0:
            counts["empty_files"] += 1
            continue
        try:
            obj = load_trace_file(path)
            file_traces = 0
            for location, trace in traces_in(obj):
                digest = semantic_hash(trace)
                history.setdefault(digest, [relative, location])
                file_traces += 1
            if file_traces:
                counts["trace_files"] += 1
                counts["trace_occurrences"] += file_traces
        except (ValueError, OSError) as error:
            failures.append({"file": relative, "bytes": path.stat().st_size, "error": str(error)})
        if counts["files"] % 200 == 0:
            print("INDEX", dict(counts), "unique", len(history), flush=True)
    save(INDEX, {"root": str(ROOT), "counts": dict(counts), "failures": failures, "fingerprints": history})
    print("HISTORY", dict(counts), "unique", len(history), "unreadable", len(failures), flush=True)


def eligibility():
    # Execute the unchanged archived mask, including its historical self-check.
    rule = FO / "stage1_6_2/scripts/eligibility.py"
    scope = {"__file__": str(rule)}
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile(rule.read_bytes(), str(rule), "exec"), scope)
    return scope["audit"], scope["label"]


def audit_batches():
    archive = orjson.loads(INDEX.read_bytes())
    archived = archive["fingerprints"]
    audit, label = eligibility()
    rows = []
    batches = []
    accepted = []
    seen = {}
    paths = sorted((DATA / "raw").glob("batch_*.json"))
    if len(paths) > 20:
        raise ValueError("Raw proposal cap exceeded")
    for path in paths:
        name = path.stem
        log = DATA / "logs" / f"{name}.log"
        log_bytes = log.read_bytes()
        completed = "Wrote 10 samples to file." in log_bytes.decode("utf-16", errors="replace")
        with path.open("rb") as raw:
            raw_digest = hashlib.file_digest(raw, "sha256").hexdigest()
        batches.append({"batch": name, "sampler_completed": completed,
                        "raw_bytes": path.stat().st_size, "raw_sha256": raw_digest,
                        "raw_written_utc": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(),
                        "sampler_log_sha256": hashlib.sha256(log_bytes).hexdigest(),
                        "command": ["provengo.bat", "--batch-mode", "sample", "--overwrite", "--size",
                                    "10", "--max-length", "80", "-o", str(path), "."],
                        "working_directory": str(ROOT)})
        if not completed:
            # Reserve all ten against the proposal cap. Keep the interrupted
            # raw file for auditing and exclude it from candidate admission.
            rows.extend({"batch": name, "batch_slot": slot, "origin": "natural",
                         "reasons": ["interrupted_acquisition"]} for slot in range(10))
            continue
        lean = [lean_trace(t) for t in load_trace_file(path)]
        if len(lean) != 10:
            raise ValueError(f"Unexpected raw batch size: {path.name}")
        lean_path = DATA / "lean" / path.name
        if not lean_path.exists():
            save(lean_path, lean)
        elif orjson.loads(lean_path.read_bytes()) != lean:
            raise ValueError(f"Previously recorded lean batch changed: {path.name}")
        batches[-1]["lean_sha256"] = hashlib.sha256(lean_path.read_bytes()).hexdigest()
        for slot, trace in enumerate(lean):
            short = trace_hash(trace)
            semantic = semantic_hash(trace)
            flags = audit(trace)
            reasons = []
            if short in FAILURE_HASHES:
                reasons.append("known_failure_hash")
            if flags:
                reasons.append(label(flags))
            if semantic in archived:
                reasons.append("historical_semantic_duplicate")
            if semantic in seen:
                reasons.append("campaign_semantic_duplicate")
            row = {"batch": name, "batch_slot": slot, "origin": "natural", "trace_hash": short,
                   "semantic_sha256": semantic, "reasons": reasons, "eligibility_flags": flags,
                   "historical_match": archived.get(semantic), "earlier_proposal": seen.get(semantic)}
            seen.setdefault(semantic, [name, slot])
            rows.append(row)
            if not reasons:
                accepted.append((row, trace))
    return archive, batches, rows, accepted


def assemble(mode):
    archive, batches, rows, accepted = audit_batches()
    print("PROPOSALS", len(rows), "eligible_unique", len(accepted), "rejected", len(rows) - len(accepted),
          "reasons", dict(collections.Counter(reason for row in rows for reason in row["reasons"])),
          flush=True)
    if mode == "preview":
        return
    pools = []
    assigned = min(120, len(accepted) // 10 * 10)
    for offset in range(0, assigned, 10):
        pool_id = f"stage1_6_13_natural_pool_{offset // 10:02}"
        members = accepted[offset:offset + 10]
        path = DATA / "pools" / f"{pool_id}.json"
        save(path, [trace for _, trace in members])
        pools.append({"pool_id": pool_id, "file": path.name,
                      "pool_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                      "trace_provenance": [row for row, _ in members]})
    save(DATA / "population_manifest.json", {
        "eligibility_version": "stage1_6_1_static_eligibility_v1", "batch_size": 10,
        "maximum_trace_depth": 80, "sampler": "provengo.bat --batch-mode sample",
        "historical_counts": archive["counts"], "historical_failures": archive["failures"],
        "historical_unique_fingerprints": len(archive["fingerprints"]),
        "semantic_fingerprint": "Ordered event data with runtime envelope and callback removed; "
                                "REST origin removed; JSON body and header keys normalized; model IDs retained.",
        "rejected_failure_hashes": sorted(FAILURE_HASHES),
        "proposals": rows, "batches": batches, "eligible_unique": len(accepted),
        "eligible_unassigned": len(accepted) - assigned, "pools": pools,
    })


if __name__ == "__main__":
    command, = sys.argv[1:]
    if command == "index":
        index_history()
    elif command in {"preview", "assemble"}:
        assemble(command)
    else:
        raise SystemExit("Expected index, preview or assemble")
