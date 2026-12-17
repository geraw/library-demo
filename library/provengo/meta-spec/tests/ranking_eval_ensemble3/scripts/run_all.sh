#!/bin/bash
# Ensemble-size-3 follow-up campaign. Reuses the 3 EXISTING, already-verified 10-trace pools from
# ../ranking_eval_post_fuzzing/pools/ READ-ONLY (never writes there, never regenerates them).
# 3 pools x 8 functions x 3 repetitions = 72 real provengo ensemble executions, ensemble size 3.
set -uo pipefail

PROVENGO_DIR="/c/Users/layan/library-demo/library/provengo"
SOURCE_POOLS_DIR="$PROVENGO_DIR/meta-spec/tests/ranking_eval_post_fuzzing/pools"
EVALDIR="$PROVENGO_DIR/meta-spec/tests/ranking_eval_ensemble3"
SCRIPTS="$EVALDIR/scripts"
export PATH="$PATH:/c/Program Files/Provengo/Provengo Cli"

FUNCS="ws1BalancedRankingFunction mink2RankingFunction mink3RankingFunction mink5RankingFunction iw2ProfileBRankingFunction hy2ProfileBLinearRankingFunction hy3ProfileALogRankingFunction combinedCoverageFunctionV3"
POOLS="1 2 3"
REPS="1 2 3"
DISK_FLOOR_GB=20
STOPFILE="$EVALDIR/STOPPED_EARLY.txt"

check_disk() {
    local avail_kb avail_gb
    avail_kb=$(df --output=avail "/c" 2>/dev/null | tail -1 | tr -d ' ')
    avail_gb=$((avail_kb / 1024 / 1024))
    echo "[disk] available: ${avail_gb}GB"
    if [ "$avail_gb" -lt "$DISK_FLOOR_GB" ]; then
        echo "STOP: disk space below ${DISK_FLOOR_GB}GB floor (${avail_gb}GB available). Halting safely." | tee "$STOPFILE"
        exit 1
    fi
}

cd "$PROVENGO_DIR" || exit 1
echo "=== Pre-flight disk check ==="
check_disk

for pool in $POOLS; do
    POOLFILE="$SOURCE_POOLS_DIR/pool${pool}.json"
    if [ ! -s "$POOLFILE" ]; then
        echo "STOP: expected existing pool $POOLFILE not found - this campaign must reuse the verified ensemble-size-5 pools, not generate new ones." | tee -a "$STOPFILE"
        exit 1
    fi
    echo ""
    echo "=== POOL $pool: reusing existing verified pool (read-only) - $POOLFILE ==="

    for fn in $FUNCS; do
        for rep in $REPS; do
            check_disk
            OUTFILE="$EVALDIR/raw_ensembles/pool${pool}_${fn}_rep${rep}.json"
            LOGFILE="$EVALDIR/logs/pool${pool}_${fn}_rep${rep}.log"
            RESULTFILE="$EVALDIR/raw_results/pool${pool}_${fn}_rep${rep}.json"
            if [ -s "$RESULTFILE" ]; then
                echo "--- pool=$pool fn=$fn rep=$rep already recorded, skipping (resume) ---"
                continue
            fi
            echo "--- pool=$pool fn=$fn rep=$rep (ensemble size 3) ---"
            ATTEMPT=1
            MAX_ATTEMPTS=2
            VALID=0
            RANK=""
            while [ "$ATTEMPT" -le "$MAX_ATTEMPTS" ]; do
                provengo.bat ensemble -s "$POOLFILE" -o "$OUTFILE" --ranking-function="$fn" --size=3 . > "$LOGFILE" 2>&1
                sleep 2
                RANK=$(grep -oE "rank [0-9]+\.[0-9]+" "$LOGFILE" | grep -oE "[0-9]+\.[0-9]+" | tail -1)
                if [ -z "$RANK" ] || [ ! -s "$OUTFILE" ]; then
                    echo "attempt $ATTEMPT: no rank parsed or output missing for pool=$pool fn=$fn rep=$rep"
                    ATTEMPT=$((ATTEMPT + 1))
                    continue
                fi
                if node -e "JSON.parse(require('fs').readFileSync(process.argv[1],'utf8'))" "$OUTFILE" 2>/dev/null; then
                    VALID=1
                    break
                else
                    echo "attempt $ATTEMPT: output JSON failed to parse for pool=$pool fn=$fn rep=$rep (file I/O issue, not a scoring bug) - retrying" | tee -a "$EVALDIR/FAILED_RUNS.txt"
                    ATTEMPT=$((ATTEMPT + 1))
                fi
            done
            if [ "$VALID" -ne 1 ]; then
                echo "FAILED (exhausted $MAX_ATTEMPTS attempts, excluded): pool=$pool fn=$fn rep=$rep - output never parsed as valid JSON" | tee -a "$EVALDIR/FAILED_RUNS.txt"
                continue
            fi
            node "$SCRIPTS/record_run.js" "$pool" "$rep" "$fn" "$RANK" "$POOLFILE" "$OUTFILE"
            if [ $? -ne 0 ]; then
                echo "CRITICAL: genuine score mismatch (JSON was valid, CLI rank disagreed with Node recomputation) for pool=$pool fn=$fn rep=$rep - see raw_results/" | tee -a "$EVALDIR/SCORE_MISMATCH.txt"
            fi
        done
    done
done

echo ""
echo "=== Main experiment loop complete ==="
check_disk
echo "DONE" > "$EVALDIR/MAIN_LOOP_DONE.txt"
