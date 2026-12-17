"""Section 3 analysis: combines Phase 2's 3-function x3-repeat stability data
(ranking_framework_v2/data/stability/) with this phase's 7-function x(up to 10)-repeat extension
(ranking_framework_v3/data/stability/) into one canonicalized, exact-score-aware report.

Canonicalizes each selected ensemble to a sorted tuple of POOL TRACE INDICES (via content hash,
not file order) so that a different trace ORDER within the same selection is correctly treated as
the SAME ensemble -- the brief's explicit canonicalization requirement. Extracts the optimizer's
own reported "rank" score from the run log (full precision as printed, not re-rounded) so
`exact_ties_only` can distinguish a genuine bit-for-bit tie from merely-close scores.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
V3_DIR = HERE.parent
V2_DIR = V3_DIR.parent / "ranking_framework_v2"
POOL_PATH = V3_DIR.parents[1] / "real_fault_detection_sprint" / "data" / "fresh_pool.json"
sys.path.insert(0, str(V3_DIR / "src"))
from tie_breaking import canonicalize, exact_ties_only, complementary_diversity_score  # noqa: E402


def trace_hash(trace):
    reduced = [{"method": (e.get("data") or {}).get("method"), "url": (e.get("data") or {}).get("url"),
                "parameters": (e.get("data") or {}).get("parameters")} for e in trace]
    return hashlib.sha256(json.dumps(reduced, sort_keys=True).encode()).hexdigest()[:12]


def parse_log_scores(log_path):
    """Returns {(function, rep): rank_score} by scanning START/rank/END triples in order."""
    if not log_path.exists():
        return {}
    text = log_path.read_text(encoding="utf-8", errors="replace")
    scores = {}
    cur_fn = cur_rep = None
    for line in text.splitlines():
        m = re.search(r"START fn=(\S+) rep=(\d+)", line)
        if m:
            cur_fn, cur_rep = m.group(1), int(m.group(2))
            continue
        m = re.search(r"rank (\d+\.\d+)", line)
        if m and cur_fn is not None:
            scores[(cur_fn, cur_rep)] = float(m.group(1))
    return scores


def main():
    pool = json.loads(POOL_PATH.read_text(encoding="utf-8"))
    pool_hash_to_idx = {trace_hash(t): i for i, t in enumerate(pool)}

    all_files = sorted((V2_DIR / "data" / "stability").glob("ens_*.json")) + sorted((V3_DIR / "data" / "stability").glob("ens_*.json"))
    scores = {}
    scores.update(parse_log_scores(V2_DIR / "logs" / "stability_repeats.log"))
    scores.update(parse_log_scores(V3_DIR / "logs" / "stability_all7.log"))

    by_function = {}
    for f in all_files:
        stem = f.stem[len("ens_"):]
        fn_part, rep_part = stem.rsplit("_rep", 1)
        ensemble = json.loads(f.read_text(encoding="utf-8"))
        idx = canonicalize(tuple(str(pool_hash_to_idx.get(trace_hash(t), -1)) for t in ensemble))
        # fn_part includes "_sizeN" (from the filename); the log's "START fn=X rep=Y" line does
        # not, so the score lookup key must strip it back off -- this mismatch originally made
        # every rank_score come back None, caught by checking the parser's own output in
        # isolation (28 scores parsed fine) against main()'s zero matches, not by assumption.
        fn_only = re.sub(r"_size\d+$", "", fn_part)
        by_function.setdefault(fn_part, []).append((int(rep_part), idx, scores.get((fn_only, int(rep_part)))))

    report = {}
    for fn, reps in sorted(by_function.items()):
        reps.sort()
        scored_pairs = [(idx, s) for _, idx, s in reps if s is not None]
        exact_tied = exact_ties_only(scored_pairs) if scored_pairs else []
        unique = sorted(set(idx for _, idx, _ in reps))
        # pairwise Jaccard similarity between distinct selections (as index sets, not trace content)
        jaccards = []
        for i in range(len(unique)):
            for j in range(i + 1, len(unique)):
                a, b = set(unique[i]), set(unique[j])
                jaccards.append(len(a & b) / len(a | b) if (a | b) else 1.0)
        report[fn] = {
            "repeats": len(reps),
            "distinct_ensembles": len(unique),
            "selections": [{"rep": r, "pool_indices": list(idx), "rank_score": s} for r, idx, s in reps],
            "exact_score_ties_among_discovered": len(exact_tied),
            "mean_pairwise_jaccard_between_distinct_selections": (sum(jaccards) / len(jaccards)) if jaccards else None,
        }

    print(json.dumps(report, indent=2))
    out = V3_DIR / "data" / "stability_analysis.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nWritten to {out}", file=sys.stderr)


if __name__ == "__main__":
    main()
