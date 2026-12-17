"""Consolidates select_all_functions.js outputs + replay results (reused from Phase 4/5 + this
phase's own fresh replays) into one per-pool, per-function table of distinct faults detected,
with an explicit NOT_EVALUATED marker wherever no replay exists for that (pool, function) pair.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EVAL_DIR = ROOT.parents[1]  # .../bug_detection_eval

POOLS = ['v4_pool_0', 'v4_pool_1', 'v4_pool_2', 'v5_pool_0', 'v5_pool_1', 'v5_pool_2',
         'v5_pool_3', 'v5_pool_4', 'v5_pool_5', 'v5_pool_6', 'v5_pool_7']
FUNCS = ['combinedCoverageFunctionV3', 'ws1BalancedRankingFunction', 'mink2RankingFunction',
         'mink3RankingFunction', 'mink5RankingFunction', 'iw2ProfileBRankingFunction',
         'hy2ProfileBLinearRankingFunction', 'hy3ProfileALogRankingFunction']

POOL_EVAL_BASE = {
    'v4_pool_0': EVAL_DIR / 'ranking_framework_v4' / 'data' / 'pools_v4' / 'pool_0',
    'v4_pool_1': EVAL_DIR / 'ranking_framework_v4' / 'data' / 'pools_v4' / 'pool_1',
    'v4_pool_2': EVAL_DIR / 'ranking_framework_v4' / 'data' / 'pools_v4' / 'pool_2',
    'v5_pool_0': EVAL_DIR / 'ranking_framework_v5' / 'data' / 'pools_v5' / 'pool_0',
    'v5_pool_1': EVAL_DIR / 'ranking_framework_v5' / 'data' / 'pools_v5' / 'pool_1',
    'v5_pool_2': EVAL_DIR / 'ranking_framework_v5' / 'data' / 'pools_v5' / 'pool_2',
    'v5_pool_3': EVAL_DIR / 'ranking_framework_v5' / 'data' / 'pools_v5' / 'pool_3',
    'v5_pool_4': EVAL_DIR / 'ranking_framework_v5' / 'data' / 'pools_v5' / 'pool_4',
    'v5_pool_5': EVAL_DIR / 'ranking_framework_v5' / 'data' / 'pools_v5' / 'pool_5',
    'v5_pool_6': EVAL_DIR / 'ranking_framework_v5' / 'data' / 'pools_v5' / 'pool_6',
    'v5_pool_7': EVAL_DIR / 'ranking_framework_v5' / 'data' / 'pools_v5' / 'pool_7',
}


def load_replay_lookup(pool_key):
    """Returns {index_tuple_str: replay_result_dict} for a given pool, from BOTH the prior-phase
    eval_A.json/eval_hy3_A.json files AND this phase's own data/replays/*.json."""
    lookup = {}
    base = POOL_EVAL_BASE[pool_key]
    for suffix in ['_eval_A.json', '_eval_hy3_A.json']:
        fp = Path(str(base) + suffix)
        if fp.exists():
            d = json.loads(fp.read_text(encoding='utf-8'))
            lookup[str(tuple(d['indices']))] = d
    replays_dir = ROOT / 'data' / 'replays'
    if replays_dir.exists():
        for fp in replays_dir.glob(f'{pool_key}_*.json'):
            d = json.loads(fp.read_text(encoding='utf-8'))
            lookup[str(tuple(d['indices']))] = d
    return lookup


def main():
    rows = []
    for pool_key in POOLS:
        summ = json.loads((ROOT / 'data' / 'selections' / pool_key / 'summary.json').read_text(encoding='utf-8'))
        replay_lookup = load_replay_lookup(pool_key)
        for r in summ:
            idx_key = str(tuple(r['indices']))
            replay = replay_lookup.get(idx_key)
            row = {
                'pool': pool_key,
                'function': r['function'],
                'selected_indices': r['indices'],
                'score': r['score'],
                'num_exact_ties': r['ties'],
            }
            if replay:
                row['status'] = 'EVALUATED'
                row['detected'] = replay['detected']
                row['num_detected'] = len(replay['detected'])
                row['applicable_evaluated'] = replay['applicable_evaluated']
                row['num_applicable'] = len(replay['applicable_evaluated'])
                row['status_by_fault'] = replay['status_by_fault']
            else:
                row['status'] = 'NOT_EVALUATED'
                row['detected'] = None
                row['num_detected'] = None
            rows.append(row)
    out_path = ROOT / 'data' / 'consolidated_results.json'
    out_path.write_text(json.dumps(rows, indent=2), encoding='utf-8')
    evaluated = sum(1 for r in rows if r['status'] == 'EVALUATED')
    print(f'Consolidated {len(rows)} (pool,function) rows: {evaluated} evaluated, {len(rows) - evaluated} NOT_EVALUATED.')
    print(f'Wrote {out_path}')


if __name__ == '__main__':
    main()
