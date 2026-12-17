"""Read-only analysis of frozen selections and completed replay evidence."""
import json
from collections import Counter
from statistics import mean, median

from run import MANIFEST, events, read
from replay_protocol import UNRESOLVED_STATUSES


def compare(a, b):
    if a is None or b is None:
        return {"class": "pending"}
    wins = {f for f, v in a.items() if v == "DETECTED" and b[f] not in UNRESOLVED_STATUSES and b[f] != "DETECTED"}
    losses = {f for f, v in b.items() if v == "DETECTED" and a[f] not in UNRESOLVED_STATUSES and a[f] != "DETECTED"}
    delta = sum(v == "DETECTED" for v in a.values()) - sum(v == "DETECTED" for v in b.values())
    lo = delta - sum(v in UNRESOLVED_STATUSES for v in b.values())
    hi = delta + sum(v in UNRESOLVED_STATUSES for v in a.values())
    verdict = ("unresolved" if lo != hi else "trade" if wins and losses else
               "win" if wins else "loss" if losses else "tie")
    return {"class": verdict, "gains": sorted(wins), "losses": sorted(losses), "bounds": [lo,hi]}


def main():
    manifest = read(MANIFEST)
    matrix = manifest["matrix"]
    journal = events()
    requests = manifest["requests"]
    results = {r["key"]: r for r in journal if r["type"] == "RESULT"}
    aliases = {
        key: f"{req['pool']}.{i+1}"
        for p in range(8) for i,(key, req) in enumerate((key,req) for key,req in requests.items() if req["pool"]==p)
    }
    result_rows = {}
    for key, row in results.items():
        result_rows[aliases[key]] = {
            "outcome":row["outcome"], "statuses":row["status_by_fault"], "seconds":row["wall_seconds"],
            "failure_detail": {f:e for f,e in row["result"].get("fault_evidence",{}).items()
                               if UNRESOLVED_STATUSES.intersection(e["trace_status_counts"])},
        }
    summary = []
    for arm in matrix["arms"]:
        i = arm["id"]
        refs = set([arm.get("reference"), arm.get("architectureReference"), *arm.get("singles", [])]) - {None,i}
        if i<=8 and i!=1:
            refs.add(1)
        if i==70:
            refs.add(8)
        if 19<=i<=23:
            refs.add(i-5)
        if i in (8,10,15,20,24):
            refs.update({8,10,15,20,24}-{i})
        rows = [pool["selections"][i-1] for pool in matrix["pools"]]
        row = {"id":i,"name":arm["description"],"selection":[aliases[s["key"]] for s in rows],
               "fixed_denominator_changes":sum(s.get("fixed",s)["indices"]!=s["indices"] for s in rows)}
        for ref in sorted(refs):
            outcomes = []
            changed = 0
            deltas = []
            swaps = []
            for s,pool in zip(rows,matrix["pools"],strict=True):
                b = pool["selections"][ref-1]
                changed += s["key"] != b["key"]
                swaps.append(5-len(set(s["indices"]) & set(b["indices"])))
                sa = results.get(s["key"], {}).get("status_by_fault")
                sb = results.get(b["key"], {}).get("status_by_fault")
                # A shared replay key fixes the paired difference at zero
                # even if its absolute fault outcomes are unresolved.
                outcomes.append({"class":"same", "bounds":[0,0]} if s["key"] == b["key"] else compare(sa,sb))
                if str(ref) in s["referenceScores"]:
                    deltas.append(round(s["score"]-s["referenceScores"][str(ref)], 9))
            resolved = [x["bounds"][0] for x in outcomes
                        if x["class"] not in ("pending","unresolved")]
            row[str(ref)] = {"changed":changed, "classes":dict(Counter(x["class"] for x in outcomes)),
                            "gains":dict(Counter(f for x in outcomes for f in x.get("gains",[]))),
                            "losses":dict(Counter(f for x in outcomes for f in x.get("losses",[]))),
                            "bounds":[x.get("bounds") for x in outcomes],
                            "score_gain_min_max":[min(deltas),max(deltas)] if deltas else None,
                            "resolved_mean":mean(resolved) if resolved else None,
                            "resolved_median":median(resolved) if resolved else None,
                            "trace_swaps":swaps}
        summary.append(row)
    print(json.dumps({
        "stop":[x for x in journal if x["type"]=="STOP"],
        "budget":manifest["cap"],"launches":sum(x["type"]=="LAUNCH" for x in journal),
        "outcomes":dict(Counter(r["outcome"] for r in results.values())),
        "manifest_tiers":dict(Counter(r["tier"] for r in requests.values())),
        "wall_seconds":round(sum(r["wall_seconds"] for r in results.values()),3),
        "unique_ensembles":{aliases[k]:req["indices"] for k,req in requests.items()},
        "results":result_rows,"arms":summary,
    }))


if __name__ == "__main__":
    main()
