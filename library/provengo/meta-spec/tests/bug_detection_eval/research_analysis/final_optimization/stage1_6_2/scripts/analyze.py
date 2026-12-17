"""Independent arithmetic check and exact paired selection metrics."""
import hashlib
import itertools
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

STAGE = Path(__file__).resolve().parents[1]
FO = STAGE.parent
DATA = STAGE / "data"
sys.path.insert(0, str(FO / "stage1_4_cache_infrastructure/scripts"))
from replay_cache import PREFLIGHT_DIR, canonical_key
from replay_protocol import EVALUATOR_VERSION, valid_result

read = lambda p: json.loads(p.read_text(encoding="utf-8"))
profiles = {"A":[1,3,3,3,1], "B":[2,1,2,1,4], "C":[1,2,2,2,1], "D":[1,1,5,5,1]}


def credit(n, architecture):
    if architecture == "presence":
        return int(n > 0)
    if architecture == "log":
        return math.log(1+n)/math.log(6)
    if architecture == "linear":
        return n/5
    k = int(architecture[3:])
    return min(n,k)/k


def weighted(counts, architecture, weights=None):
    weights = weights or [1]*len(counts)
    return sum(w*credit(n,architecture) for n,w in zip(counts,weights,strict=True))/sum(weights)


def reference(method, native, rest, ctd, sprint_counts, sprint_pairs):
    key=method["id"]
    s=weighted(native,"presence")
    if key in ("rankingFunction","ctdParameterCoverageFunction","A24"):
        return 100*(s if key=="rankingFunction" else ctd)
    if method["family"] == "Sprint State-only":
        rule={"sevenFeatureBinaryCoverage":"presence","repetitionSensitiveCoverage":"linear",
              "minKSevenFeatureCoverage":"min2"}.get(key)
        return 100*(weighted(sprint_counts,rule) if rule else sprint_pairs/21)
    if method["family"] == "Archived screening":
        p=method["params"]
        if "NL1" in key:
            return 100*math.sqrt(s*ctd)
        if "NL2" in key:
            return 100*2*s*ctd/(s+ctd) if s+ctd else 0
        if "NL3" in key:
            return 100*math.sqrt((s*s+ctd*ctd)/2)
        rule="min"+str(p["k"]) if "k" in p else p.get("freq","presence")
        state=weighted(native,rule,profiles.get(p.get("profile")))
        return 100*(p["wState"]*state+p["wCtd"]*ctd)
    arm=method["spec"]
    n=arm["id"]
    if n <= 8:
        rule,profile,share = [
            ("presence",None,.5),("presence",None,.5),("min2",None,.5),("min3",None,.5),
            ("min5",None,.5),("presence","B",.7),("linear","B",.6),("log","A",.5)
        ][n-1]
        return 100*(share*weighted(native,rule,profiles.get(profile))+(1-share)*ctd)
    if n >= 103:
        orig=weighted(native,"log",profiles["A"])
        state=.5*orig+.2*weighted(rest[7:],"log") if n==103 else .7*orig
        return 100*(state+.3*ctd)
    values=[rest[i-1] for i in arm["set"]]
    share=arm["stateShare"]
    state=weighted(values,arm["architecture"],arm.get("weights"))
    return 100*(share*state+(1-share)*ctd)


def compare(a,b,pools):
    return {
        "exact_non_degenerate":sum(p["winners"][a]["indices"]==p["winners"][b]["indices"]
                                   for p in pools if len(p["candidates"])>1),
        "overlap_by_pool":[len(set(p["winners"][a]["indices"]) & set(p["winners"][b]["indices"]))
                           for p in pools],
        "max_score_delta":max(abs(r["scores"][a]-r["scores"][b]) for p in pools for r in p["candidates"]),
    }


def main():
    data=read(DATA/"ensemble_scores.json")
    pools, methods=data["pools"],data["methods"]
    maxerr=0
    for p in pools:
        ix=p["mask"]["included"]
        expected=list(itertools.combinations(ix,5))
        if [tuple(r["indices"]) for r in p["candidates"]]!=expected:
            raise ValueError("Candidate enumeration mismatch")
        for row in p["candidates"]:
            ids=row["indices"]
            native=[sum(f in p["markerRows"][i] for i in ids) for f in data["features"][:5]]
            rest=[sum(p["values"][i][k] for i in ids) for k in range(12)]
            ctd=set().union(*(set(p["per_trace_ctd"][i]) for i in ids))
            if native!=row["native_counts"] or rest!=row["state_counts"] or ctd!=set(row["ctd_units"]):
                raise ValueError("Independent observation mismatch")
            seven=[{f for f in data["seven_features"] if p["sevenRows"][i][f]} for i in ids]
            counts=[sum(f in s for s in seven) for f in data["seven_features"]]
            pairs=set().union(*(set(itertools.combinations(sorted(s),2)) for s in seven))
            for method, actual in zip(methods,row["scores"],strict=True):
                independent=reference(method,native,rest,len(ctd)/26,counts,len(pairs))
                maxerr=max(maxerr,abs(independent-actual))
    if maxerr>1e-10:
        raise ValueError(f"Independent score mismatch: {maxerr}")
    columns={m["id"]:i for i,m in enumerate(methods)}
    groups=defaultdict(list)
    for i,m in enumerate(methods):
        groups[tuple(tuple(p["winners"][i]["indices"]) for p in pools)].append(m["id"])
    costs=[]
    historical=read(FO/"stage1_6/data/manifest.json")["requests"]
    for p in pools:
        mask=p["mask"]
        distinct={}
        for method,w in zip(methods,p["winners"],strict=True):
            identity=tuple(w["indices"])
            row=distinct.setdefault(identity,{"indices":w["indices"],"methods":[]})
            row["methods"].append(method["id"])
        for row in distinct.values():
            k=canonical_key(mask["pool_id"],row["indices"],EVALUATOR_VERSION)
            record_path=PREFLIGHT_DIR/(hashlib.sha256(f"{k}|{mask['pool_sha256']}".encode()).hexdigest()+".json")
            record=read(record_path) if record_path.exists() else None
            row["compatible_hit"]=bool(record and record.get("pool_id")==mask["pool_id"]
                and record.get("pool_content_hash")==mask["pool_sha256"]
                and valid_result(record,row["indices"],reusable=True))
            row["historical_attempt"]=k in historical
        costs.append(list(distinct.values()))
    pairwise=[[compare(a,b,pools) for b in range(len(methods))] for a in range(len(methods))]
    result={"verified_scores":sum(len(p["candidates"]) for p in pools)*len(methods),
            "max_score_error":maxerr,"columns":columns,
            "selection_groups":[{"members":names,"winners":indices} for indices,names in groups.items()],
            "pairwise":pairwise,"replay_keys":costs}
    with (DATA/"comparison_metrics.json").open("x",encoding="utf-8") as out:
        json.dump(result,out,separators=(",",":"))
    print(json.dumps({"verified_scores":result["verified_scores"],"max_score_error":maxerr,
                      "selection_groups":len(groups),"keys":[len(p) for p in costs],
                      "compatible_hits":sum(row["compatible_hit"] for p in costs for row in p)}))


if __name__=="__main__":
    main()
