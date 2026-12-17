#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
V4SRC=../ranking_framework_v4/src
LOG=logs/run_remaining.log
: > "$LOG"

echo "=== primary (mink5) eval, pools 1-7 ===" >> "$LOG"
for i in 1 2 3 4 5 6 7; do
  for cfg in A B C; do
    python "$V4SRC/evaluate_selected_ensemble.py" "data/pools_v5/pool_${i}.json" "data/pools_v5/pool_${i}_select_${cfg}.json" "pool${i}_${cfg}" "data/pools_v5/pool_${i}_eval_${cfg}.json" >> "$LOG" 2>&1
  done
  echo "pool $i primary done" >> "$LOG"
done

echo "=== secondary (hy3ProfileALog) select+eval, pools 0-2 ===" >> "$LOG"
for i in 0 1 2; do
  for cfg in A B C; do
    python src/select_ensemble_hy3.py "data/pools_v5/pool_${i}_extraction.json" "$cfg" "data/pools_v5/pool_${i}_select_hy3_${cfg}.json" >> "$LOG" 2>&1
    python "$V4SRC/evaluate_selected_ensemble.py" "data/pools_v5/pool_${i}.json" "data/pools_v5/pool_${i}_select_hy3_${cfg}.json" "pool${i}_hy3_${cfg}" "data/pools_v5/pool_${i}_eval_hy3_${cfg}.json" >> "$LOG" 2>&1
  done
  echo "pool $i secondary done" >> "$LOG"
done

echo "ALL_DONE" >> "$LOG"
