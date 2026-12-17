import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SWEEP = HERE.parent / "data" / "weight_ctd_sweep"

part7_rows, part8_rows = [], []
for f in sorted(SWEEP.glob("pool_*.json"), key=lambda p: int(p.stem.split("_")[1])):
    idx = int(f.stem.split("_")[1])
    d = json.loads(f.read_text())
    baseline = d["part7"]["A_50_50"]["selected_indices"]
    for name, r in d["part7"].items():
        part7_rows.append({"pool": idx, "config": name, "indices": r["selected_indices"],
                            "score": r["score"], "ties": r["num_exact_ties"],
                            "changed_vs_baseline": r["selected_indices"] != baseline})
    base8 = d["part8"]["r50_50"]["selected_indices"]
    for name, r in d["part8"].items():
        part8_rows.append({"pool": idx, "config": name, "indices": r["selected_indices"],
                            "score": r["score"], "ties": r["num_exact_ties"],
                            "changed_vs_baseline": r["selected_indices"] != base8})

n_pools = len({r["pool"] for r in part7_rows})
print(f"Pools aggregated: {n_pools}")
print("\n=== Part 7 (individual weight on 2 retained features, fixed 50/50 state/CTD) ===")
for config in ["A_50_50", "B_70_30", "C_30_70", "D_80_20", "E_20_80"]:
    changed = sum(1 for r in part7_rows if r["config"] == config and r["changed_vs_baseline"])
    print(f"  {config}: changed selection vs 50/50 in {changed}/{n_pools} pools")

print("\n=== Part 8 (State/CTD ratio, equal intra-state weighting) ===")
for config in ["r100_0", "r75_25", "r60_40", "r50_50", "r40_60", "r25_75", "r0_100"]:
    changed = sum(1 for r in part8_rows if r["config"] == config and r["changed_vs_baseline"])
    print(f"  {config}: changed selection vs 50/50 in {changed}/{n_pools} pools")

out = {"part7": part7_rows, "part8": part8_rows, "n_pools": n_pools}
(HERE.parent / "data" / "weight_ctd_sweep_aggregated.json").write_text(json.dumps(out, indent=2))
print("\nWrote aggregated results.")
