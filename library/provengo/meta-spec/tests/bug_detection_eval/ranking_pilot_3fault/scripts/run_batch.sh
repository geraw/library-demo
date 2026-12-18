#!/bin/bash
# Scores and 3-fault-evaluates every candidate ensemble in raw_ensembles/, resumable (skips any
# candidate whose result file already exists).
set -uo pipefail
PILOT="/c/Users/layan/library-demo/library/provengo/meta-spec/tests/bug_detection_eval/ranking_pilot_3fault"
cd "$PILOT" || exit 1

pool_for() {
    local name="$1"
    if [[ "$name" == track1_* ]]; then
        rest="${name#track1_}"
        size=$(echo "$rest" | grep -oE 'size[0-9]+' | grep -oE '[0-9]+')
        pool=$(echo "$rest" | grep -oE 'pool[0-9]+' | grep -oE '[0-9]+')
        echo "pools/track1_natural/size${size}_pool${pool}.json"
    elif [[ "$name" == track2_* ]]; then
        rest="${name#track2_}"
        size=$(echo "$rest" | grep -oE 'size[0-9]+' | grep -oE '[0-9]+')
        pool=$(echo "$rest" | grep -oE 'pool[0-9]+' | grep -oE '[0-9]+')
        echo "pools/track2_fault_relevant_selected/size${size}_pool${pool}.json"
    fi
}

for ENS in raw_ensembles/*.json; do
    NAME=$(basename "$ENS" .json)
    SCORE_OUT="raw_results/${NAME}_score.json"
    RESULT_OUT="raw_results/${NAME}_result.json"
    POOL=$(pool_for "$NAME")
    if [ -z "$POOL" ] || [ ! -s "$POOL" ]; then
        echo "--- $NAME: pool not ready yet, skipping for now ---"
        continue
    fi
    if [ ! -s "$SCORE_OUT" ]; then
        node scripts/../../ranking_pilot/scripts/score_candidate.js "$POOL" "$ENS" > "$SCORE_OUT" 2> "logs/${NAME}_score.err"
    fi
    if [ -s "$RESULT_OUT" ]; then
        echo "--- $NAME already evaluated, skipping ---"
        continue
    fi
    echo "=== $NAME ==="
    python scripts/evaluate_candidate_3fault.py "$ENS" "$RESULT_OUT" 2>&1 | tee "logs/${NAME}_eval.log"
done
echo "BATCH PASS COMPLETE"
