"""Stage 4.54 Part 4: real-SUT positive-control validation for ANY variant trace of any of the
three fault families -- generalizes Stage 4.53's three per-family replay_merged_*.py scripts
(each hardcoded to its own canonical trace) into one reusable battery, so every NEW variant gets
the exact same real-SUT rigor before being admitted to the candidate population.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
EVAL_DIR = HERE.parents[1]
sys.path.insert(0, str(EVAL_DIR))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "ranking_framework_v3" / "src"))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "ranking_framework_v2" / "src"))
sys.path.insert(0, str(EVAL_DIR / "ranking_pilot_3fault" / "scripts"))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "final_optimization" / "full_15_fault_reassessment" / "scripts"))

import evaluate_candidate_3fault as e3f  # noqa: E402
from fault_pipeline_adapter import evaluate_candidate_body_faults  # noqa: E402
from state_fault_adapters import evaluate_candidate_state_faults, _replay_with_log, HEALTHY_STARTERS as SFA_HEALTHY, FAULTY_STARTERS as SFA_FAULTY  # noqa: E402
import b456_fault_adapters as b456  # noqa: E402
from b3_deferred_repair_adapter import find_b3_deferred_repair_candidates, _b3_deferred_repair_detected  # noqa: E402
from b2_generalized_adapter import find_b2_chain_candidates, _b2_chain_detected  # noqa: E402
from trace_observer import TraceObserver  # noqa: E402


def validate_literature(variant):
    events, starts, metas, lens = variant["events"], variant["starts"], variant["metas"], variant["lens"]
    detected = set()

    healthy = e3f.replay_full(e3f.HEALTHY_STARTERS["literature_v003"], events)
    faulty_b1 = e3f.replay_full(lambda: e3f.FAULTY_STARTERS["literature_v003"]("B1"), events)
    if healthy["ok"] and faulty_b1["ok"]:
        new_mismatches = set(faulty_b1["mismatch_indices"]) - set(healthy["mismatch_indices"])
        probe = starts["B1"] + metas["B1"]["probe_idx"]
        if probe in new_mismatches:
            detected.add("B1")

    obs = TraceObserver(events)

    def _chain_fault(fid, finder, detector):
        cands = finder(obs)
        if not cands:
            return None
        h = _replay_with_log(SFA_HEALTHY["literature_v003"], events)
        f = _replay_with_log(lambda ff=fid: SFA_FAULTY["literature_v003"](ff), events)
        if not (h["ok"] and f["ok"]):
            return {"healthy": h["infra_error"], "faulty": f["infra_error"]}
        for cand in cands:
            if detector(events, h, f, cand):
                detected.add(fid)
                break
        return None

    b2_infra = _chain_fault("B2", find_b2_chain_candidates, _b2_chain_detected)
    b3_infra = _chain_fault("B3", find_b3_deferred_repair_candidates, _b3_deferred_repair_detected)

    b456_result = b456.evaluate_candidate_b456_faults([events])
    for fid, v in b456_result["fault_detected"].items():
        if v:
            detected.add(fid)

    return detected, {"b2": b2_infra, "b3": b3_infra, "b456": b456_result.get("infra_errors")}


def validate_netbox(variant):
    events, starts, metas, lens = variant["events"], variant["starts"], variant["metas"], variant["lens"]
    detected = set()

    healthy = e3f.replay_full(e3f.HEALTHY_STARTERS["netbox_gitea"], events)
    faulty_f1 = e3f.replay_full(lambda: e3f.FAULTY_STARTERS["netbox_gitea"]("F1"), events)
    faulty_f6 = e3f.replay_full(lambda: e3f.FAULTY_STARTERS["netbox_gitea"]("F6"), events)
    if healthy["ok"] and faulty_f1["ok"]:
        if (starts["F1"] + metas["F1"]["probe_idx"]) in (set(faulty_f1["mismatch_indices"]) - set(healthy["mismatch_indices"])):
            detected.add("F1")
    if healthy["ok"] and faulty_f6["ok"]:
        if (starts["F6"] + metas["F6"]["probe_idx"]) in (set(faulty_f6["mismatch_indices"]) - set(healthy["mismatch_indices"])):
            detected.add("F6")

    body_result = evaluate_candidate_body_faults([events], fault_ids=("F2", "F5"))
    for fid, v in body_result["fault_detected"].items():
        if v:
            detected.add(fid)
    state_result = evaluate_candidate_state_faults([events], fault_ids=("F3", "F4"))
    for fid, v in state_result["fault_detected"].items():
        if v:
            detected.add(fid)

    return detected, {"body": body_result["infra_errors"], "state": state_result["infra_errors"]}


def validate_featurefuzz(variant):
    events = variant["events"]
    detected = set()
    state_result = evaluate_candidate_state_faults([events], fault_ids=("C1", "C3"))
    for fid, v in state_result["fault_detected"].items():
        if v:
            detected.add(fid)
    return detected, {"state": state_result["infra_errors"]}


FAMILY_VALIDATORS = {
    "literature_v003": (validate_literature, {"B1", "B2", "B3", "B4", "B5", "B6"}),
    "netbox_gitea": (validate_netbox, {"F1", "F2", "F3", "F4", "F5", "F6"}),
    "featurefuzz": (validate_featurefuzz, {"C1", "C3"}),
}


def run_one(family, variant):
    validator, expected = FAMILY_VALIDATORS[family]
    detected, infra = validator(variant)
    ok = detected == expected
    print(f"{family:16s} {variant['variant_name']:30s} detected={sorted(detected)} expected={sorted(expected)} OK={ok}")
    if infra:
        for k, v in infra.items():
            if v:
                print("  infra_errors:", k, v)
    return {"family": family, "variant_name": variant["variant_name"], "hash": variant["content_hash"],
            "detected": sorted(detected), "expected": sorted(expected), "all_expected_confirmed": ok,
            "infra_errors": infra}


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    from variant_builders import ALL_LITERATURE_VARIANTS, ALL_NETBOX_VARIANTS, ALL_FEATUREFUZZ_VARIANTS

    only = sys.argv[1] if len(sys.argv) > 1 else "all"
    results = []
    if only in ("all", "literature_new"):
        for b in ALL_LITERATURE_VARIANTS[1:]:  # skip variant_1 (already validated in Stage 4.53)
            results.append(run_one("literature_v003", b()))
    if only in ("all", "netbox_new"):
        for b in ALL_NETBOX_VARIANTS[1:]:
            results.append(run_one("netbox_gitea", b()))
    if only in ("all", "featurefuzz_new"):
        for b in ALL_FEATUREFUZZ_VARIANTS[1:]:
            results.append(run_one("featurefuzz", b()))

    out_path = HERE / "data" / "variants_real_sut_validation.json"
    out_path.parent.mkdir(exist_ok=True, parents=True)
    existing = json.loads(out_path.read_text()) if out_path.exists() else []
    existing = [r for r in existing if r["variant_name"] not in {r2["variant_name"] for r2 in results}]
    out_path.write_text(json.dumps(existing + results, indent=2))
    print("\nWrote", out_path)
    all_ok = all(r["all_expected_confirmed"] for r in results)
    print("ALL NEW VARIANTS REAL-SUT CONFIRMED:", all_ok)
    sys.exit(0 if all_ok else 1)
