#!/usr/bin/env bash
# Phase 6: generate 15 genuinely fresh, independent candidate pools for the independent validation
# of the final challenger vs. the original five STATE_FEATURES. Count (15) decided before any pool
# was generated -- within the brief's "preferably 15-20" range, written into frozen_config.json
# before this script ran. No --seed flag exists in this provengo CLI version; independence is
# verified post-hoc by trace hashing against ALL prior pools (11 development + 10 Phase-4 fresh).
set -euo pipefail
PROVENGO="/c/Program Files/Provengo/Provengo Cli/provengo.bat"
PROJECT_DIR="/c/Users/layan/library-demo/library/provengo"
OUT_DIR="/c/Users/layan/library-demo/library/provengo/meta-spec/tests/bug_detection_eval/research_analysis/final_optimization/phase_6_final_state_validation/data/pools_p6"
LOG="/c/Users/layan/library-demo/library/provengo/meta-spec/tests/bug_detection_eval/research_analysis/final_optimization/phase_6_final_state_validation/logs/pool_generation.log"
mkdir -p "$OUT_DIR" "$(dirname "$LOG")"
: > "$LOG"
cd "$PROJECT_DIR"
for i in 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14; do
  FREE_GB=$(df -k /c 2>/dev/null | tail -1 | awk '{print int($4/1024/1024)}')
  echo "free space before pool $i: ${FREE_GB}GB" >> "$LOG"
  if [ "$FREE_GB" -lt 5 ]; then
    echo "STOPPED_LOW_DISK before pool $i (${FREE_GB}GB free)" >> "$LOG"
    exit 1
  fi
  OUT="$OUT_DIR/pool_${i}.json"
  echo "=== $(date -u -Iseconds) generating pool $i ===" >> "$LOG"
  T0=$(date +%s)
  "$PROVENGO" --batch-mode sample --overwrite --size 10 --max-length 80 -o "$OUT" . >> "$LOG" 2>&1
  T1=$(date +%s)
  echo "pool $i done in $((T1-T0))s" >> "$LOG"
done
echo "ALL_POOLS_DONE" >> "$LOG"
