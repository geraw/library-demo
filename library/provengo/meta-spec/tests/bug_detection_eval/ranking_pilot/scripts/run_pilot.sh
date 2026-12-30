#!/bin/bash
# Scores and fault-evaluates every candidate ensemble in raw_ensembles/, writing
# raw_results/<name>_score.json and raw_results/<name>_result.json for each. Resumable: skips
# any candidate whose result file already exists.
set -uo pipefail
PILOT="/c/Users/layan/library-demo/library/provengo/meta-spec/tests/bug_detection_eval/ranking_pilot"
POOL="$PILOT/pools/pilot_size3_pool1.json"
cd "$PILOT" || exit 1

for ENS in raw_ensembles/*.json; do
    NAME=$(basename "$ENS" .json)
    SCORE_OUT="raw_results/${NAME}_score.json"
    RESULT_OUT="raw_results/${NAME}_result.json"
    if [ -s "$RESULT_OUT" ]; then
        echo "--- $NAME already done, skipping ---"
        continue
    fi
    echo "=== $NAME ==="
    node scripts/score_candidate.js "$POOL" "$ENS" > "$SCORE_OUT" 2> "logs/${NAME}_score.err"
    python scripts/evaluate_candidate.py "$ENS" "$RESULT_OUT" 2>&1 | tee "logs/${NAME}_eval.log"
done
echo "PILOT EVALUATION COMPLETE"
