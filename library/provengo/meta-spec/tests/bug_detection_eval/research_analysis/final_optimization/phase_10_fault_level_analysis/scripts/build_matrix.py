import json, csv, itertools
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
P9 = BASE.parent / "phase_9_advanced_state_implementation"
d = json.load(open(P9 / "data" / "comparison_result.json", encoding="utf-8"))
rows = d["rows"]
primary_faults = d["primary_faults"]  # ['B1','F1','F6','F2','F5','F3','F4','C3','B2']
pools = sorted(set(r["pool"] for r in rows))
configs = sorted(set(r["config"] for r in rows))
assert len(rows) == len(pools) * len(configs) == 88

ALL_FAULTS = sorted(set(primary_faults) | {"C1"})  # include C1 for completeness in the full matrix

# index rows
idx = {(r["pool"], r["config"]): r for r in rows}

# ---- 1. Full matrix CSV: pool, config, fault, status ----
out_csv = BASE / "data"
out_csv.mkdir(parents=True, exist_ok=True)
with open(out_csv / "fault_detection_matrix.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["pool", "config", "fault", "status"])
    for pool in pools:
        for config in configs:
            r = idx[(pool, config)]
            for fault in ALL_FAULTS:
                status = r["status_by_fault"].get(fault, "NOT_EVALUATED")
                w.writerow([pool, config, fault, status])

# ---- 2. Per pool: detected-set identity check across configs (vs A) ----
offsets = []  # faults gained by one config, lost by another, net count same
identical_everywhere = True
per_pool_detected_sets = {}
for pool in pools:
    a_detected = set(idx[(pool, "A")]["detected_primary"])
    per_pool_detected_sets[pool] = {"A": a_detected}
    for config in configs:
        if config == "A":
            continue
        det = set(idx[(pool, config)]["detected_primary"])
        per_pool_detected_sets[pool][config] = det
        gained = det - a_detected
        lost = a_detected - det
        if gained or lost:
            identical_everywhere = False
            offsets.append({
                "pool": pool, "config": config,
                "gained_vs_A": sorted(gained), "lost_vs_A": sorted(lost)
            })

# ---- 3. Pairwise: any two NON-baseline configs differ from each other in detected set? ----
cross_config_diffs = []
for pool in pools:
    sets = per_pool_detected_sets[pool]
    non_a_configs = [c for c in configs if c != "A"]
    for c1, c2 in itertools.combinations(non_a_configs, 2):
        if sets[c1] != sets[c2]:
            cross_config_diffs.append({
                "pool": pool, "config1": c1, "config2": c2,
                "only_in_1": sorted(sets[c1] - sets[c2]),
                "only_in_2": sorted(sets[c2] - sets[c1]),
            })

# ---- 4. Blind spot analysis: per fault, applicability and detection across everything ----
blind_spots = {}
for fault in primary_faults:
    statuses = [idx[(pool, config)]["status_by_fault"].get(fault) for pool in pools for config in configs]
    n_detected = statuses.count("DETECTED")
    n_not_detected = statuses.count("NOT_DETECTED")
    n_na = statuses.count("NOT_APPLICABLE")
    n_ne = statuses.count("NOT_EVALUATED")
    n_replay_err = statuses.count("REPLAY_ERROR")
    n_oracle_err = statuses.count("ORACLE_ERROR")
    n_applicable = n_detected + n_not_detected + n_replay_err + n_oracle_err
    blind_spots[fault] = {
        "DETECTED": n_detected, "NOT_DETECTED": n_not_detected,
        "NOT_APPLICABLE": n_na, "NOT_EVALUATED": n_ne,
        "REPLAY_ERROR": n_replay_err, "ORACLE_ERROR": n_oracle_err,
        "applicable_total": n_applicable,
        "detection_rate_when_applicable": round(n_detected / n_applicable, 3) if n_applicable else None,
    }

# C1 separately (always NOT_APPLICABLE per Phase 9's own disclosure)
c1_statuses = [idx[(pool, config)]["status_by_fault"].get("C1") for pool in pools for config in configs]
c1_summary = {s: c1_statuses.count(s) for s in set(c1_statuses)}

result = {
    "pools": pools,
    "configs": configs,
    "primary_faults": primary_faults,
    "identical_detected_set_everywhere_vs_A": identical_everywhere,
    "offsets_vs_A": offsets,
    "cross_config_pairwise_diffs": cross_config_diffs,
    "blind_spots": blind_spots,
    "c1_summary": c1_summary,
    "per_pool_detected_sets": {p: {c: sorted(s) for c, s in v.items()} for p, v in per_pool_detected_sets.items()},
}

with open(out_csv / "fault_level_analysis_result.json", "w", encoding="utf-8") as f:
    json.dump(result, f, indent=2)

print("identical_detected_set_everywhere_vs_A:", identical_everywhere)
print("num offsets_vs_A:", len(offsets))
print("num cross_config_pairwise_diffs:", len(cross_config_diffs))
print()
print("Blind spot summary (fault: detected/applicable, rate):")
for fault, s in blind_spots.items():
    print(f"  {fault}: {s['DETECTED']}/{s['applicable_total']} applicable, rate={s['detection_rate_when_applicable']}, NE={s['NOT_EVALUATED']}, RE={s['REPLAY_ERROR']}, OE={s['ORACLE_ERROR']}, NA={s['NOT_APPLICABLE']}")
print()
print("C1 status summary across all 88 cells:", c1_summary)
