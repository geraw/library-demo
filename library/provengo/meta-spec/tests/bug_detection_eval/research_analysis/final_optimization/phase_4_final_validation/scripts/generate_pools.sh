#!/usr/bin/env bash
# Phase 4 section 4: generate 10 genuinely fresh, independent candidate pools. Decided count (10)
# before any pool was generated, per frozen_config.json. No --seed flag exists in this provengo
# CLI version (confirmed in prior phases); independence is verified post-hoc by trace hashing.
set -euo pipefail
PROVENGO="/c/Program Files/Provengo/Provengo Cli/provengo.bat"
PROJECT_DIR="/c/Users/layan/library-demo/library/provengo"
OUT_DIR="/c/Users/layan/library-demo/library/provengo/meta-spec/tests/bug_detection_eval/research_analysis/final_optimization/phase_4_final_validation/data/pools_p4"
LOG="/c/Users/layan/library-demo/library/provengo/meta-spec/tests/bug_detection_eval/research_analysis/final_optimization/phase_4_final_validation/logs/pool_generation.log"
mkdir -p "$OUT_DIR"
: > "$LOG"
cd "$PROJECT_DIR"
for i in 0 1 2 3 4 5 6 7 8 9; do
  OUT="$OUT_DIR/pool_${i}.json"
  echo "=== $(date -u -Iseconds) generating pool $i ===" >> "$LOG"
  T0=$(date +%s)
  "$PROVENGO" --batch-mode sample --overwrite --size 10 --max-length 80 -o "$OUT" . >> "$LOG" 2>&1
  T1=$(date +%s)
  echo "pool $i done in $((T1-T0))s" >> "$LOG"
done
echo "ALL_POOLS_DONE" >> "$LOG"
