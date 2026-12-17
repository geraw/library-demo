"""Stage 4.57 Part 8: real-SUT validation of every selection produced by run_ablation_selections.py
(Arms H/I/G2/D2). Same unmodified evaluate_ensemble_full_v4 as Stage 4.56. Part 9/11-style
preflight (disk + lingering process check) before every launch. Writes one result file per
ensemble incrementally plus a running per-arm summary. Skips any selection whose result file
already exists (safe to re-run after adding new selections).
"""
from __future__ import annotations
import json
import shutil
import sys
import time
from pathlib import Path

MIN_FREE_GB = 5.0

HERE = Path(__file__).parent
EVAL_DIR = HERE.parents[1]
sys.path.insert(0, str(EVAL_DIR))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "ranking_framework_v3" / "src"))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "ranking_framework_v2" / "src"))
sys.path.insert(0, str(EVAL_DIR / "ranking_pilot_3fault" / "scripts"))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "final_optimization" / "full_15_fault_reassessment" / "scripts"))
sys.path.insert(0, str(EVAL_DIR / "research_analysis" / "final_optimization" / "stage1_4_cache_infrastructure" / "scripts"))

from evaluate_selected_ensemble_v4 import evaluate_ensemble_full_v4  # noqa: E402

SEL_DIRS = [HERE / "data" / "selections"]
RESULTS_DIR = HERE / "data" / "results"


def arm_of(name):
    for prefix in ["armH_mixed_motifB", "armI_mixed_motifC",
                   "armG2_mixed_bestmotifs_repl", "armD2_mixed_restR50_repl"]:
        if name.startswith(prefix):
            return prefix
    return "unknown"


def main(limit=None):
    RESULTS_DIR.mkdir(exist_ok=True, parents=True)
    sel_files = []
    for d in SEL_DIRS:
        if d.exists():
            sel_files.extend(sorted(d.glob("arm*_sel*.json")))
    if limit:
        sel_files = sel_files[:limit]

    summary = {}
    for sel_path in sel_files:
        name = sel_path.stem
        arm = arm_of(name)
        summary.setdefault(arm, [])
        result_path = RESULTS_DIR / f"{name}_result.json"
        if result_path.exists():
            existing = json.loads(result_path.read_text())
            print(f"SKIP {name}: already evaluated (n={len(existing['detected'])})")
            summary[arm].append({"name": name, "detected": existing["detected"], "n_detected": len(existing["detected"])})
            continue

        free_gb = shutil.disk_usage(str(HERE)).free / 1e9
        if free_gb < MIN_FREE_GB:
            print(f"ABORTING before {name}: only {free_gb:.1f}GB free (< {MIN_FREE_GB}GB floor)")
            break
        print(f"[preflight] {free_gb:.1f}GB free before {name}")

        ensemble = json.loads(sel_path.read_text())
        t0 = time.time()
        result = evaluate_ensemble_full_v4(ensemble, list(range(len(ensemble))), label=f"stage4_57_{name}")
        result["wall_time_s"] = round(time.time() - t0, 1)
        result_path.write_text(json.dumps(result, indent=2, default=str))
        print(f"{name}: detected={result['detected']} n={len(result['detected'])} notes={result['notes']} time={result['wall_time_s']}s", flush=True)
        summary[arm].append({"name": name, "detected": result["detected"], "n_detected": len(result["detected"])})

    (RESULTS_DIR / "_summary.json").write_text(json.dumps(summary, indent=2))
    for arm, rows in summary.items():
        counts = [r["n_detected"] for r in rows]
        if counts:
            print(f"\n=== {arm}: n={len(counts)} mean={sum(counts)/len(counts):.2f} min={min(counts)} max={max(counts)} ===")
            print("counts:", counts)
    return 0


if __name__ == "__main__":
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else None
    sys.exit(main(limit))
