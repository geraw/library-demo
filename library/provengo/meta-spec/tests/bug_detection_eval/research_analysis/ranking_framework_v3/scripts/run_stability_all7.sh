#!/usr/bin/env bash
# Section 3: extend Phase 2's 3-function x3-repeat stability probe to all 7 RESEARCH ranking
# functions (production combinedCoverageFunctionV3 already has 3 repeats from Phase 2 at
# ranking_framework_v2/data/stability/ens_combinedCoverageFunctionV3_size3_rep{1,2,3}.json --
# reused here, not rerun, per "reuse existing results when compatible").
# No --seed flag exists (confirmed again from `provengo ensemble --help`); each "repeat" is an
# independent process invocation with identical arguments against the SAME existing pool
# (real_fault_detection_sprint/data/fresh_pool.json -- no new pool generated).
# Measured cost from Phase 2's log: 9 runs in 8m29s (~56.5s/run). 7 functions x 10 repeats = 70
# runs, ~66 min -- run in background while other Phase-3 work proceeds in parallel.
set -euo pipefail
PROVENGO="/c/Program Files/Provengo/Provengo Cli/provengo.bat"
PROJECT_DIR="/c/Users/layan/library-demo/library/provengo"
POOL="/c/Users/layan/library-demo/library/provengo/meta-spec/tests/bug_detection_eval/real_fault_detection_sprint/data/fresh_pool.json"
OUT_DIR="/c/Users/layan/library-demo/library/provengo/meta-spec/tests/bug_detection_eval/research_analysis/ranking_framework_v3/data/stability"
LOG="/c/Users/layan/library-demo/library/provengo/meta-spec/tests/bug_detection_eval/research_analysis/ranking_framework_v3/logs/stability_all7.log"

FUNCTIONS=("ws1BalancedRankingFunction" "mink2RankingFunction" "mink3RankingFunction" "mink5RankingFunction" "iw2ProfileBRankingFunction" "hy2ProfileBLinearRankingFunction" "hy3ProfileALogRankingFunction")
REPEATS=10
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
