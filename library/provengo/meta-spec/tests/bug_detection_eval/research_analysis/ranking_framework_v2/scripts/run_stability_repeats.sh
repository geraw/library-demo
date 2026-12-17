#!/usr/bin/env bash
# Section 3 repeated-seed/repeated-run stability probe. provengo ensemble exposes no --seed flag
# (confirmed via `provengo ensemble --help`), so "independent seeds" here means independent
# process invocations with identical arguments against the same existing pool
# (real_fault_detection_sprint/data/fresh_pool.json, not a new pool) -- this is the only way to
# probe optimizer determinism/tie-breaking without touching StrictGuidedRun.java.
set -euo pipefail
PROVENGO="/c/Program Files/Provengo/Provengo Cli/provengo.bat"
PROJECT_DIR="/c/Users/layan/library-demo/library/provengo"
POOL="/c/Users/layan/library-demo/library/provengo/meta-spec/tests/bug_detection_eval/real_fault_detection_sprint/data/fresh_pool.json"
OUT_DIR="/c/Users/layan/library-demo/library/provengo/meta-spec/tests/bug_detection_eval/research_analysis/ranking_framework_v2/data/stability"
LOG="/c/Users/layan/library-demo/library/provengo/meta-spec/tests/bug_detection_eval/research_analysis/ranking_framework_v2/logs/stability_repeats.log"

FUNCTIONS=("combinedCoverageFunctionV3" "ws1BalancedRankingFunction" "mink5RankingFunction")
REPEATS=3
SIZE=3

: > "$LOG"
for fn in "${FUNCTIONS[@]}"; do
  for i in $(seq 1 $REPEATS); do
    out="$OUT_DIR/ens_${fn}_size${SIZE}_rep${i}.json"
    echo "=== $(date -Iseconds) START fn=$fn rep=$i -> $out ===" >> "$LOG"
    cd "$PROJECT_DIR"
    "$PROVENGO" ensemble --ranking-function="$fn" --size=$SIZE -s "$POOL" -o "$out" . >> "$LOG" 2>&1
    echo "=== $(date -Iseconds) END fn=$fn rep=$i exit=$? ===" >> "$LOG"
  done
done
echo "ALL_DONE" >> "$LOG"
