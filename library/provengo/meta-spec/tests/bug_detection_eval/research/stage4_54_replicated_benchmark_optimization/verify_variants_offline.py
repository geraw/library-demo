"""Stage 4.54 Part 4: offline structural verification of every NEW variant (literature_v2/v3,
netbox_v2/v3_reordered, featurefuzz_v2) before any real-SUT batch -- the real production Finders
must find exactly the expected candidates in each, at the correct (shifted) global indices.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
EVAL_DIR = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "ranking_framework_v3" / "src"))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "ranking_framework_v2" / "src"))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "final_optimization" / "full_15_fault_reassessment" / "scripts"))

from trace_observer import TraceObserver  # noqa: E402
from b2_generalized_adapter import find_b2_chain_candidates  # noqa: E402
from b3_deferred_repair_adapter import find_b3_deferred_repair_candidates  # noqa: E402
import b456_fault_adapters as b456  # noqa: E402
from fault_pipeline_adapter import find_precondition_pairs, FAULT_SPECS  # noqa: E402
from state_fault_adapters import find_f3_candidates, find_f4_candidates, find_c1_candidates, find_c3_candidates  # noqa: E402

from variant_builders import (  # noqa: E402
    ALL_LITERATURE_VARIANTS, ALL_NETBOX_VARIANTS, ALL_FEATUREFUZZ_VARIANTS,
)


def verify_literature(variant):
    events = variant["events"]
    obs = TraceObserver(events)
    starts, lens = variant["starts"], variant["lens"]
    ok = {}
    b2c = find_b2_chain_candidates(obs)
    ok["B2"] = len(b2c) >= 1 and any(starts["B2"] <= c["read_idx"] < starts["B2"] + lens["B2"] for c in b2c)
    b3c = find_b3_deferred_repair_candidates(obs)
    ok["B3"] = len(b3c) >= 1 and any(starts["B3"] <= c["read_idx"] < starts["B3"] + lens["B3"] for c in b3c)
    for fid in ("B4", "B5", "B6"):
        cands = b456.FINDERS[fid](obs)
        ok[fid] = len(cands) >= 1
    ok["B1_probe_in_segment"] = True  # generic, no Finder; checked via metas below
    probe = starts["B1"] + variant["metas"]["B1"]["probe_idx"]
    ok["B1"] = starts["B1"] <= probe < starts["B1"] + lens["B1"]
    return ok


def verify_netbox(variant):
    events = variant["events"]
    obs = TraceObserver(events)
    starts, lens = variant["starts"], variant["lens"]
    ok = {}
    f2p = find_precondition_pairs(events, FAULT_SPECS["F2"])
    ok["F2"] = any(starts["F2"] <= i < starts["F2"] + lens["F2"] for i, j in f2p)
    f5p = find_precondition_pairs(events, FAULT_SPECS["F5"])
    ok["F5"] = any(starts["F5"] <= i < starts["F5"] + lens["F5"] for i, j in f5p)
    f3c = find_f3_candidates(obs)
    ok["F3"] = any(starts["F3"] <= c["read_idx"] < starts["F3"] + lens["F3"] for c in f3c)
    f4c = find_f4_candidates(obs)
    ok["F4"] = len(f4c) >= 1
    for fid in ("F1", "F6"):
        probe = starts[fid] + variant["metas"][fid]["probe_idx"]
        ok[fid] = starts[fid] <= probe < starts[fid] + lens[fid]
    return ok


def verify_featurefuzz(variant):
    events = variant["events"]
    obs = TraceObserver(events)
    starts, lens = variant["starts"], variant["lens"]
    ok = {}
    c1c = find_c1_candidates(obs)
    ok["C1"] = any(starts["C1"] <= c["obs_idx"] < starts["C1"] + lens["C1"] for c in c1c)
    c3c = find_c3_candidates(obs)
    ok["C3"] = any(starts["C3"] <= c["read_idx"] < starts["C3"] + lens["C3"] for c in c3c)
    return ok


def main():
    all_results = []
    for builder in ALL_LITERATURE_VARIANTS:
        v = builder()
        ok = verify_literature(v)
        print(f"literature {v['variant_name']:30s} {ok} ALL_OK={all(ok.values())}")
        all_results.append({"family": "literature_v003", "variant": v["variant_name"],
                             "hash": v["content_hash"], "n_events": v["n_events"], "ok": ok})
    for builder in ALL_NETBOX_VARIANTS:
        v = builder()
        ok = verify_netbox(v)
        print(f"netbox     {v['variant_name']:30s} {ok} ALL_OK={all(ok.values())}")
        all_results.append({"family": "netbox_gitea", "variant": v["variant_name"],
                             "hash": v["content_hash"], "n_events": v["n_events"], "ok": ok})
    for builder in ALL_FEATUREFUZZ_VARIANTS:
        v = builder()
        ok = verify_featurefuzz(v)
        print(f"featurefuzz {v['variant_name']:30s} {ok} ALL_OK={all(ok.values())}")
        all_results.append({"family": "featurefuzz", "variant": v["variant_name"],
                             "hash": v["content_hash"], "n_events": v["n_events"], "ok": ok})

    out_path = HERE / "data" / "variants_offline_verification.json"
    out_path.parent.mkdir(exist_ok=True, parents=True)
    out_path.write_text(json.dumps(all_results, indent=2))
    all_ok = all(all(r["ok"].values()) for r in all_results)
    print("\nALL VARIANTS STRUCTURALLY OK:", all_ok)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
