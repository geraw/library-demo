"""Freeze mechanism-based one-trace representatives, then execute once."""
import json
import os
import sys
from pathlib import Path

import diagnostic_evaluator as diag
sys.path.insert(0,str(diag.FO / "stage1_4_1_operational_readiness/scripts"))
from timeout_runner import run_with_timeout

DATA = Path(__file__).resolve().parents[1] / "data"
FRESH = diag.FO / "stage1_5_fresh_populations/data"
MANIFEST = DATA / "pilot_manifest.json"
JOURNAL = DATA / "pilot_journal.jsonl"
CAP = 8


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def freeze():
    audit = read(DATA / "historical_annotations.json")
    provenance = read(FRESH / "fresh_population_provenance.json")["pools"]
    positions = {}
    for p,row in enumerate(provenance):
        path = FRESH / f"pools_fresh/pool_{p}.json"
        for i,(trace,h,origin) in enumerate(zip(read(path),row["trace_hashes"],row["origins"],strict=True)):
            if diag.trace_hash(trace)!=h:
                raise ValueError("Pool hash mismatch")
            positions.setdefault(h, (p,i,origin,str(path),trace))
    failures = audit["failures"]
    bad = {x["trace_hash"] for x in failures}
    groups = {
        "unbound USER": {x["trace_hash"] for x in failures if x["healthy"] and x["healthy"][4].startswith("USER")},
        "unbound BOOK": {x["trace_hash"] for x in failures if x["healthy"] and x["healthy"][4].startswith("BOOK")},
        "faulty-only F1": {x["trace_hash"] for x in failures
                           if x["fault"]=="F1" and not x["healthy"] and x.get("faulty") and x["faulty"][5]},
        "faulty-only C3": {x["trace_hash"] for x in failures
                           if x["fault"]=="C3" and not x["healthy"] and x.get("faulty") and x["faulty"][5]},
        "mixed F1": {x["trace_hash"] for x in failures
                     if x["fault"]=="F1" and x["healthy"] and x.get("faulty") and x["faulty"][5]},
        "F3 finder/guard gap": set(),
        "clean natural": {h for h,x in positions.items() if h not in bad and x[2]=="natural"},
        "clean enriched": {h for h,x in positions.items() if h not in bad and x[2]!="natural"},
    }
    for h, (_,_,_,_,trace) in positions.items():
        if h in bad:
            continue
        events=[e for e in trace if e.get("data",{}).get("lib")=="REST"]
        if diag.STATE["F3"](diag.original.sfa.TraceObserver(events)):
            statuses=[next(iter(e["data"].get("expectedResponseCodes",[])),None) for e in events]
            if not diag.f3_trigger_deletions(events,statuses):
                groups["F3 finder/guard gap"].add(h)
    unique={}
    for label, hashes in groups.items():
        h=min(hashes)
        p,i,origin,path,_=positions[h]
        row=unique.setdefault(h,{"pool":p,"index":i,"origin":origin,"path":path,
                                  "trace_hash":h,"strata":[]})
        row["strata"].append(label)
    with MANIFEST.open("x",encoding="utf-8") as handle:
        json.dump({"version":diag.VERSION,"cap":CAP,"representatives":list(unique.values())},handle,indent=2)
    print(json.dumps(list(unique.values()),indent=2))


def assert_expected(record, strata):
    evidence=record["fault_evidence"]
    for fault,row in evidence.items():
        for side,arm in row["arms"].items():
            failure=arm["failure"]
            if failure and failure["kind"] not in {"unbound_input","failed_creation"}:
                raise ValueError(f"Unexpected {fault}/{side} failure: {failure}")
            if arm["transport"]:
                raise ValueError(f"Unexpected {fault}/{side} transport failure")
        if row["status"]=="ORACLE_ERROR":
            raise ValueError(f"Unexpected oracle error: {fault}")
    def failure(f,side):
        return evidence[f]["arms"].get(side,{}).get("failure")
    for label in strata:
        if label.startswith("unbound"):
            b=failure("B1","healthy")
            if not b or b["kind"]!="unbound_input" or not b["placeholder"].startswith(label.split()[-1]):
                raise ValueError("Unbound-input witness mismatch")
        if label.startswith("faulty-only") or label=="mixed F1":
            fault=label.split()[-1]
            b=failure(fault,"faulty")
            if not b or b["kind"]!="failed_creation" or bool(failure(fault,"healthy"))!=(label=="mixed F1"):
                raise ValueError("Arm divergence witness mismatch")
        if label=="F3 finder/guard gap":
            if evidence["F3"]["status"]!="NOT_EVALUATED" or not evidence["F3"]["arms"]:
                raise ValueError("F3 guard gap witness mismatch")
        if label.startswith("clean") and any(
            arm["failure"] for row in evidence.values() for arm in row["arms"].values()
        ):
            raise ValueError("Clean representative unexpectedly failed replay")


def execute():
    manifest=read(MANIFEST)
    if manifest["version"]!=diag.VERSION or manifest["cap"]!=CAP:
        raise ValueError("Unexpected manifest protocol")
    reps=manifest["representatives"]
    if not reps or len(reps)>CAP or len({row["trace_hash"] for row in reps})!=len(reps):
        raise ValueError("Invalid pilot budget")
    with JOURNAL.open("x",encoding="utf-8") as log:
        def journal(row):
            log.write(json.dumps(row)+"\n")
            log.flush()
            os.fsync(log.fileno())
        for n,row in enumerate(reps,1):
            diag.check_disk()
            if diag.trace_hash(read(Path(row["path"]))[row["index"]])!=row["trace_hash"]:
                raise ValueError("Frozen trace changed")
            path=DATA/f"pilot_{n}.json"
            journal({"launch":n,"type":"LAUNCH","out":str(path),**row})
            result=run_with_timeout([sys.executable,"-B",str(Path(diag.__file__)),row["path"],
                                     str(row["pool"]),str(row["index"]),str(path)],timeout_s=600)
            journal({"launch":n,"type":"PROCESS_RESULT",**vars(result)})
            if result.outcome!="COMPLETED" or result.returncode!=0 or not path.exists():
                raise SystemExit(f"STOP launch {n}: {result.outcome} {result.stderr_tail}")
            record=read(path)
            if not diag.valid_result(record,row["pool"],row["index"],row["trace_hash"]):
                raise SystemExit(f"STOP launch {n}: evidence contract")
            assert_expected(record,row["strata"])
            journal({"launch":n,"type":"VALIDATED","statuses":record["status_by_fault"]})
            print(f"{n}/{len(reps)} {row['trace_hash']} {row['strata']} {result.elapsed_s}s",flush=True)
        journal({"type":"STOP","reason":"approved diagnostic pilot complete","launches":len(reps)})


if __name__=="__main__":
    {"freeze":freeze,"execute":execute}[sys.argv[1]]()
