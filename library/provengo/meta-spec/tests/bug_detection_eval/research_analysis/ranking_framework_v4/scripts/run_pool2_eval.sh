#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for cfg in A B C; do
  python src/evaluate_selected_ensemble.py data/pools_v4/pool_2.json data/pools_v4/pool_2_select_${cfg}.json pool2_${cfg} data/pools_v4/pool_2_eval_${cfg}.json
done
