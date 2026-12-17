"""One-trace diagnostic evaluator. The original driver still sends every request."""
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
FO = HERE.parents[1]
sys.path.insert(0, str(FO / "full_15_fault_reassessment/scripts"))
import evaluate_selected_ensemble_v4 as original
import fault_pipeline_adapter as body
import replay_driver as rd
import sut_launcher
from replay_protocol import FAULT_IDS, SIX_STATUSES

VERSION = "v4_14fault_plus_b3_diagnostic_2"
STATUS_FAULTS = original.FAULTS
FAMILY = {**original.FAULT_FAMILY_V4, **original.b456.FAULT_FAMILY,
          **{f: s["family"] for f, s in body.FAULT_SPECS.items()},
          **{f: s[0] for f, s in STATUS_FAULTS.items()}}
BODY = body.FAULT_SPECS
STATE = {**original.FINDERS_V4, **{f: getattr(original.b456, f"find_{f.lower()}_candidates")
                                   for f in original.B456_FAULTS}}
DETECTORS = {**original.DETECTORS_V4, **{f: getattr(original.b456, f"_{f.lower()}_detected")
                                       for f in original.B456_FAULTS}}


def trace_hash(trace):
    return hashlib.sha256(json.dumps(trace, sort_keys=True).encode()).hexdigest()[:16]


def check_disk():
    if shutil.disk_usage(HERE).free < 5_000_000_000:
        raise SystemExit("STOP: disk below 5 GB")


def binding_failure(error, events, rows):
    """Describe the failed binding. These labels do not alter replay."""
    index = len(rows)
    event = events[index]["data"] if index < len(events) else {}
    match = re.search(r"Unmapped placeholder referenced: ([A-Z]+\d+)", str(error))
    key = match.group(1) if match else None
    previous = []
    for i, row in enumerate(rows):
        d = events[i]["data"]
        kind = rd.ENTITY_TYPE_BY_PATH.get(urlsplit(d["url"]).path)
        if kind and d["method"] == "POST" and (d.get("parameters") or {}).get("id") is not None:
            if kind + str(d["parameters"]["id"]) == key:
                previous.append({"index": i, "status": row.detail.get("actual_status"),
                                 "expected": d.get("expectedResponseCodes", []),
                                 "binding": row.detail.get("captured_id_mapping")})
    cause = ("failed_creation" if previous and previous[-1]["status"] != 201
             else "successful_creation_without_binding" if previous
             else "unbound_input")
    return {"kind": cause if key else "invalid_input_or_driver_exception",
            "phase": "translate_request" if key else "replay",
            "exception_type": type(error).__name__, "message": str(error),
            "index": index, "event": event, "placeholder": key, "prior_creations": previous}


def replay_arm(starter, events):
    rows, checks, bindings = [], [], {}
    failure = None
    phase = "startup"
    server = None
    check_disk()
    try:
        with starter() as sut:
            server = {"pid": sut.pid, "port": sut.port, "label": sut.label}
            phase = "reset"
            rd.reset_sut(sut.base_url)
            phase = "replay"
            # This is the original request loop, with caller-owned containers
            # so diagnostics survive every exception, including transport gaps.
            rd._replay_full_trace_inner(events, sut.base_url, bindings, rows, checks)
    except Exception as exc:
        failure = (binding_failure(exc, events, rows) if phase == "replay" else
                   {"kind": "environment", "phase": phase, "exception_type": type(exc).__name__,
                    "message": str(exc)})
    transport = [{"kind": "transport_failure", "phase": "http",
                  "exception_type": str(row.detail["infra_error"]).split(":",1)[0],
                  "index": row.index, "message": row.detail["infra_error"]}
                 for row in rows if row.detail.get("infra_error")]
    return {"log": rows, "id_map": bindings, "checks": checks, "server": server,
            "failure": failure, "transport": transport, "requested":len(events)}


def trustworthy(arm, index):
    return index < len(arm["log"]) and not any(x["index"] <= index for x in arm["transport"])


def f3_trigger_deletions(events, statuses):
    """Check the mutant's actual guard against witnessed healthy transitions."""
    obs = original.sfa.TraceObserver(events)
    holds, loans, returned, eligible = {}, set(), set(), []
    for i, (event, status) in enumerate(zip(events, statuses)):
        d = event["data"]
        m, path = d["method"], urlsplit(d["url"]).path
        u = obs.write_param_key(i, "userId", "USER")
        b = obs.write_param_key(i, "bookId", "BOOK")
        if m == "POST" and path == "/loans" and status == 201:
            loans.add((u,b))
        if m == "DELETE" and path.startswith("/loans/") and status == 200:
            loans.discard((u,b))
            returned.add(b)
        if m == "POST" and path == "/holds" and status == 201:
            holds[obs.write_param_key(i, "id", "HOLD")] = b
        if m == "DELETE" and path.startswith("/holds/") and status == 200:
            keys = obs.path_keys(i)
            if keys:
                target = keys[0]
                book = holds.pop(target, None)
                if book and book in returned and book in holds.values() and all(y != book for _,y in loans):
                    eligible.append((i,target,book))
    return eligible


def body_verdict(events, h, f, spec, candidate):
    first, second = candidate
    if not trustworthy(h, second) or not trustworthy(f, second):
        return None
    field, actor = spec["body_field"], spec["actor_field"]
    hb, fb = [arm["log"][second].detail for arm in (h,f)]
    if hb.get("actual_status") != 201 or fb.get("actual_status") != 201:
        return None
    hb, fb = hb.get("actual_body"), fb.get("actual_body")
    if not all(isinstance(obj,dict) and field in obj for obj in (hb,fb)):
        return None
    a,b = [body._real_entity_key(events[i]["data"].get("parameters",{}).get(actor), actor)
            for i in (first,second)]
    def binding_at(arm, key):
        mapping = {}
        for row in arm["log"][:second+1]:
            mapping.update(row.detail.get("captured_id_mapping", {}))
        return mapping.get(key)
    first_f, second_f, second_h = binding_at(f,a), binding_at(f,b), binding_at(h,b)
    if None in (first_f, second_f, second_h) or hb[field] != second_h:
        return None
    return first_f != second_f and fb[field] == first_f


def state_verdict(fault, events, h, f, candidate):
    indices = [v for k,v in candidate.items() if k.endswith("_idx") or k=="unfiltered_read"]
    if not indices or not all(trustworthy(arm,max(indices)) for arm in (h,f)):
        return None
    for key in ("read_idx", "final_read_idx", "unfiltered_read"):
        if key in candidate and any(arm["log"][candidate[key]].detail.get("actual_body") is None
                                    for arm in (h,f)):
            return None
    if fault == "F3":
        statuses = [r.detail.get("actual_status") for r in h["log"]]
        guards = f3_trigger_deletions(events,statuses)
        if not any(i < candidate["read_idx"] and hold == candidate["deleted_hold"]
                   and book == candidate["book"] for i,hold,book in guards):
            return None
    return DETECTORS[fault](events,h,f,candidate)


def classify(fault, events, candidates, h, f):
    common = [(a,b) for a,b in zip(h["checks"],f["checks"])
              if a.index == b.index and trustworthy(h,a.index) and trustworthy(f,b.index)]
    different = [{"index": a.index, "healthy": a.actual_status, "faulty": b.actual_status,
                  "expected": a.expected_codes} for a,b in common if a.match is True and b.match is False]
    hc, fc = h["failure"], f["failure"]
    reasons = []
    for arm, failure in (("healthy",hc),("faulty",fc)):
        if failure:
            reasons.append({"arm":arm,**failure})
    if fc and not hc and fc["kind"] == "failed_creation":
        reasons.append({"arm":"faulty","kind":"downstream_replay_failure","phase":"translate_request",
                        "index":fc["index"],"prior_creations":fc["prior_creations"]})
    if different:
        reasons.append({"kind":"mutant_arm_http_divergence","events":different})
    reasons.extend({"arm": side, **item} for side,arm in (("healthy",h),("faulty",f))
                   for item in arm["transport"])
    unresolved = bool(hc or fc or h["transport"] or f["transport"])
    if fault in STATUS_FAULTS:
        verdicts = ([{"verdict":True,"witness":item} for item in different] or
                    [{"verdict":None if unresolved or len(common)!=len(events) or
                      any(a.match is not True for a,_ in common) else False}])
    else:
        verdicts = []
        for candidate in candidates:
            try:
                value = (body_verdict(events,h,f,BODY[fault],candidate) if fault in BODY
                         else state_verdict(fault,events,h,f,candidate))
            except (IndexError, KeyError, TypeError, AttributeError, ValueError) as exc:
                reasons.append({"kind":"oracle_exception","exception_type":type(exc).__name__,"message":str(exc)})
                value = None
            verdicts.append({"verdict":value,"candidate":candidate})
    if any(row["verdict"] is None for row in verdicts):
        reasons.append({"kind":"missing_oracle_evidence"})
    if any(row["verdict"] is True for row in verdicts):
        status = "DETECTED"
    elif unresolved:
        status = "REPLAY_ERROR"
    elif any(x["kind"]=="oracle_exception" for x in reasons):
        status = "ORACLE_ERROR"
    elif not verdicts or any(row["verdict"] is None for row in verdicts):
        status = "NOT_EVALUATED"
    else:
        status = "NOT_DETECTED"
    return {"status":status,"verdicts":verdicts,"reasons":reasons,
            "complete": not unresolved and bool(verdicts) and all(row["verdict"] is not None for row in verdicts)}


def serialize_arm(arm, events):
    return {"server":arm["server"],"requested":len(events),
            "last_completed_index":max((row.index for row in arm["log"]
                                        if row.detail.get("actual_status") is not None),default=None),
            "events":[{"index":row.index,"expected_status":events[row.index]["data"].get("expectedResponseCodes",[]),
                       **row.detail} for row in arm["log"]],
            "id_map":arm["id_map"],"failure":arm["failure"],"transport":arm["transport"]}


def evaluate(trace, pool, index):
    events = [e for e in trace if e.get("data",{}).get("lib")=="REST"]
    if not events:
        raise ValueError("Diagnostic trace has no REST evidence")
    observer = original.sfa.TraceObserver(events)
    entries = {}
    for fault in sorted(FAULT_IDS):
        candidates = ([{}] if fault in STATUS_FAULTS else
                      body.find_precondition_pairs(events,BODY[fault]) if fault in BODY else
                      STATE[fault](observer) if fault in STATE else [])
        if not candidates:
            entries[fault] = {"status":"NOT_APPLICABLE","complete":True,"verdicts":[],
                              "reasons":[{"kind":"policy_exclusion" if fault=="C2" else "no_finder_match"}],"arms":{}}
            continue
        family = FAMILY[fault]
        h = replay_arm(original.sfa.HEALTHY_STARTERS[family],events)
        f = replay_arm(lambda: original.sfa.FAULTY_STARTERS[family](fault),events)
        entries[fault] = {**classify(fault,events,candidates,h,f),
                          "arms":{"healthy":serialize_arm(h,events),"faulty":serialize_arm(f,events)}}
    return {"fault_inventory_version":VERSION,"pool":pool,"trace_index":index,
            "trace_hash":trace_hash(trace),"indices":[index],
            "status_by_fault":{f:row["status"] for f,row in entries.items()},"fault_evidence":entries}


def valid_result(record, pool, index, digest, *, reusable=False):
    if (record.get("fault_inventory_version")!=VERSION or record.get("pool")!=pool
            or record.get("trace_hash")!=digest or record.get("trace_index")!=index
            or record.get("indices")!=[index]):
        return False
    scores, evidence = record.get("status_by_fault",{}),record.get("fault_evidence",{})
    if set(scores)!=FAULT_IDS or set(evidence)!=FAULT_IDS or scores["C2"]!="NOT_APPLICABLE":
        return False
    for fault, row in evidence.items():
        status = scores[fault]
        verdicts = row.get("verdicts",[])
        reasons = row.get("reasons",[])
        arms = row.get("arms",{})
        if (status not in SIX_STATUSES or row.get("status")!=status
                or type(row.get("complete")) is not bool or not isinstance(reasons,list)):
            return False
        if status=="NOT_APPLICABLE":
            if arms or verdicts or not row["complete"] or not reasons:
                return False
        else:
            if set(arms)!={"healthy","faulty"} or not verdicts:
                return False
            for arm in arms.values():
                if not {"server","requested","events","last_completed_index","id_map","failure","transport"} <= set(arm):
                    return False
                if [e.get("index") for e in arm["events"]] != list(range(len(arm["events"]))):
                    return False
                if any(not {"method","url","actual_status","actual_body","expected_status"} <= set(event)
                       for event in arm["events"]):
                    return False
            observed_failure = any(a["failure"] or a["transport"] or len(a["events"])!=a["requested"]
                                   for a in arms.values())
            unknown = any(x.get("verdict") is None for x in verdicts)
            proven = any(x.get("verdict") is True for x in verdicts)
            if row["complete"] != (not observed_failure and not unknown):
                return False
            if (status=="DETECTED") != proven or (status=="NOT_DETECTED") != (row["complete"] and not proven):
                return False
        if reusable and (not row["complete"] or status not in {"DETECTED","NOT_DETECTED","NOT_APPLICABLE"}):
            return False
    return True


if __name__=="__main__":
    path,pool,index,out=sys.argv[1:]
    index=int(index)
    data=json.loads(Path(path).read_text(encoding="utf-8"))
    target=Path(out)
    sut_launcher.LOG_DIR=target.parent/"sut_logs"
    sut_launcher.LOG_DIR.mkdir(exist_ok=True)
    result=evaluate(data[index],int(pool),index)
    with target.open("x",encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
