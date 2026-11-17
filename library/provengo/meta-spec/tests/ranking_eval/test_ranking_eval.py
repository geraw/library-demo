import json
import os
import statistics
import unittest

from ranking_core import (
    Trace, load_traces, core_counts, L_vector, B_value, breadth,
    total_repeated, production_marker_score, D_mutant, D_family,
    mutants_detected, families_detected, select_by, count_ties_at_top,
    all_ensembles, tiebreak_key_primary, tiebreak_key_alternative,
    CORE_FEATURES, SECONDARY_FEATURE, PRODUCTION_FEATURES, MUTANTS, FAMILIES,
    DETECTION_MATRIX_PATH,
)


def make_row(dataset="full", trace_file="phase4_full_run1.json", trace_index=0,
             features=None, markers=None, mutants=None):
    features = features or []
    markers = markers if markers is not None else features
    mutants = mutants or {}
    return {
        "dataset": dataset,
        "trace_file": trace_file,
        "trace_index": trace_index,
        "ground_truth_state_features_observed": features,
        "ground_truth_markers_fired": markers,
        "mutants": {
            m: {"classification": mutants.get(m, "NOT_DETECTED")}
            for m in MUTANTS
        },
    }


class RealSchemaJoinTests(unittest.TestCase):
    """Section 4/17: the join between coverage data and the detection matrix
    must work against the REAL file, by stable identifier, not row position."""

    def test_detection_matrix_file_exists_and_has_90_rows(self):
        self.assertTrue(os.path.exists(DETECTION_MATRIX_PATH))
        with open(DETECTION_MATRIX_PATH) as f:
            data = json.load(f)
        self.assertEqual(len(data["rows"]), 90)

    def test_load_traces_produces_9_pools_of_10(self):
        _, traces_by_file = load_traces()
        self.assertEqual(len(traces_by_file), 9)
        for fn, traces in traces_by_file.items():
            self.assertEqual(len(traces), 10, fn)

    def test_trace_identity_is_stable_tuple_not_row_position(self):
        _, traces_by_file = load_traces()
        pool = next(iter(traces_by_file.values()))
        ids = [t.id for t in pool]
        self.assertEqual(len(ids), len(set(ids)), "duplicate trace identifiers within one pool")
        for t in pool:
            self.assertEqual(t.id, (t.dataset, t.trace_file, t.trace_index))

    def test_no_trace_id_collision_across_different_pools(self):
        _, traces_by_file = load_traces()
        all_ids = []
        for traces in traces_by_file.values():
            all_ids.extend(t.id for t in traces)
        self.assertEqual(len(all_ids), len(set(all_ids)), "trace id collided across pools")


class CoreCountingTests(unittest.TestCase):
    def test_core_counts_against_known_synthetic_values(self):
        rows = [
            make_row(trace_index=0, features=["HOLD_WITHOUT_LOAN", "LOAN_BLOCKED_VIA_USER_ONLY"]),
            make_row(trace_index=1, features=["HOLD_WITHOUT_LOAN"]),
            make_row(trace_index=2, features=[]),
        ]
        traces = [Trace(r) for r in rows]
        counts = core_counts(traces)
        self.assertEqual(counts["HOLD_WITHOUT_LOAN"], 2)
        self.assertEqual(counts["LOAN_BLOCKED_VIA_USER_ONLY"], 1)
        self.assertEqual(counts["MULTI_USER_BOOK_RELATIONS"], 0)

    def test_core_features_excludes_delete_blocked_and_via_both(self):
        self.assertNotIn("DELETE_BLOCKED_BY_HOLD_ONLY", CORE_FEATURES)
        self.assertNotIn("LOAN_BLOCKED_VIA_BOTH", CORE_FEATURES)
        self.assertEqual(len(CORE_FEATURES), 7)
        self.assertEqual(SECONDARY_FEATURE, "LOAN_BLOCKED_VIA_BOTH")

    def test_breadth_counts_distinct_core_features_at_least_once(self):
        rows = [
            make_row(trace_index=0, features=["HOLD_WITHOUT_LOAN"]),
            make_row(trace_index=1, features=["HOLD_WITHOUT_LOAN", "USER_WITH_TWO_BOOKS"]),
        ]
        traces = [Trace(r) for r in rows]
        self.assertEqual(breadth(traces), 2)

    def test_total_repeated_sums_across_traces_not_sets(self):
        rows = [
            make_row(trace_index=0, features=["HOLD_WITHOUT_LOAN"]),
            make_row(trace_index=1, features=["HOLD_WITHOUT_LOAN"]),
        ]
        traces = [Trace(r) for r in rows]
        self.assertEqual(total_repeated(traces), 2)  # not 1 - repeated coverage counts

    def test_L_vector_is_sorted_ascending(self):
        rows = [make_row(trace_index=i, features=["HOLD_WITHOUT_LOAN"] * 0) for i in range(5)]
        traces = [Trace(r) for r in rows]
        traces[0].features_gt = {"HOLD_WITHOUT_LOAN"}
        L = L_vector(traces)
        self.assertEqual(L, tuple(sorted(L)))
        self.assertEqual(len(L), 7)


class LexicographicComparisonTests(unittest.TestCase):
    def test_lex_tuple_comparison_prefers_larger_first_difference(self):
        a = ((1, 1, 1, 1, 1, 1, 5), 0)
        b = ((1, 1, 1, 1, 2, 2, 2), 0)
        self.assertTrue(b > a)  # 5th element 2>1 decides it, ignoring 7th element

    def test_secondary_B_only_breaks_full_tie_on_L(self):
        a = ((2, 2, 2, 2, 2, 2, 2), 0)
        b = ((2, 2, 2, 2, 2, 2, 2), 3)
        self.assertTrue(b > a)
        c = ((2, 2, 2, 2, 2, 2, 3), 0)
        self.assertTrue(c > b)  # L still dominates even against a higher B


class TieBreakTests(unittest.TestCase):
    def test_primary_tiebreak_prefers_lowest_index_sum(self):
        rows_a = [make_row(trace_index=i) for i in range(5)]
        rows_b = [make_row(trace_index=i + 5) for i in range(5)]
        a = [Trace(r) for r in rows_a]
        b = [Trace(r) for r in rows_b]
        self.assertLess(tiebreak_key_primary(a), tiebreak_key_primary(b))

    def test_alternative_tiebreak_is_inverse_of_primary_ordering(self):
        rows_a = [make_row(trace_index=i) for i in range(5)]
        rows_b = [make_row(trace_index=i + 5) for i in range(5)]
        a = [Trace(r) for r in rows_a]
        b = [Trace(r) for r in rows_b]
        self.assertLess(tiebreak_key_alternative(b), tiebreak_key_alternative(a))

    def test_tiebreak_never_reads_mutant_fields(self):
        # mutation-blindness: construct two ensembles identical except mutant
        # outcomes, confirm tiebreak key is unaffected
        r1 = make_row(trace_index=3, mutants={"M1": "DETECTED"})
        r2 = make_row(trace_index=3, mutants={"M1": "NOT_DETECTED"})
        t1, t2 = Trace(r1), Trace(r2)
        self.assertEqual(tiebreak_key_primary([t1]), tiebreak_key_primary([t2]))


class SelectionOrderingTests(unittest.TestCase):
    """Detection outcomes must never influence which ensemble is selected."""

    def test_select_by_ignores_mutant_field_entirely(self):
        pool = []
        for i in range(10):
            feats = ["HOLD_WITHOUT_LOAN"] if i < 5 else []
            mut = {"M1": "DETECTED"} if i % 2 == 0 else {"M1": "NOT_DETECTED"}
            pool.append(Trace(make_row(trace_index=i, features=feats, mutants=mut)))
        ens1, score1 = select_by(pool, breadth)
        # Flip every mutant outcome; selection must be identical since score_fn
        # (breadth) never reads .mutant_detected.
        for t in pool:
            for m in MUTANTS:
                t.mutant_detected[m] = not t.mutant_detected[m]
        ens2, score2 = select_by(pool, breadth)
        self.assertEqual(set(t.id for t in ens1), set(t.id for t in ens2))
        self.assertEqual(score1, score2)

    def test_exhaustive_enumeration_count_matches_binomial(self):
        pool = [Trace(make_row(trace_index=i)) for i in range(10)]
        count = sum(1 for _ in all_ensembles(pool, 5))
        self.assertEqual(count, 252)  # C(10,5)


class MutantAndFamilyUnionTests(unittest.TestCase):
    def test_mutant_union_detected_if_any_trace_detects(self):
        rows = [
            make_row(trace_index=0, mutants={"M1": "NOT_DETECTED"}),
            make_row(trace_index=1, mutants={"M1": "DETECTED"}),
        ]
        traces = [Trace(r) for r in rows]
        self.assertEqual(mutants_detected(traces), {"M1"})
        self.assertEqual(D_mutant(traces), 1)

    def test_m2_or_m3_counts_as_one_family_not_two(self):
        rows = [make_row(trace_index=0, mutants={"M2": "DETECTED", "M3": "DETECTED"})]
        traces = [Trace(r) for r in rows]
        fams = families_detected(traces)
        self.assertIn("F2_deletion_guard", fams)
        self.assertEqual(D_family(traces), 1)  # not 2, even though both M2 and M3 fired

    def test_family_detected_with_only_one_of_m2_m3(self):
        rows = [make_row(trace_index=0, mutants={"M2": "DETECTED"})]
        traces = [Trace(r) for r in rows]
        self.assertEqual(D_family(traces), 1)

    def test_no_detection_gives_zero(self):
        rows = [make_row(trace_index=0)]
        traces = [Trace(r) for r in rows]
        self.assertEqual(D_mutant(traces), 0)
        self.assertEqual(D_family(traces), 0)

    def test_all_four_mutants_gives_three_families_not_four(self):
        rows = [make_row(trace_index=0, mutants={m: "DETECTED" for m in MUTANTS})]
        traces = [Trace(r) for r in rows]
        self.assertEqual(D_mutant(traces), 4)
        self.assertEqual(D_family(traces), 3)  # F1, F2 (collapsed M2+M3), F3


class ProductionScoreTests(unittest.TestCase):
    def test_production_score_uses_markers_not_ground_truth(self):
        # feature present in ground truth but NOT in markers must not count
        row = make_row(trace_index=0, features=["HOLD_WITHOUT_LOAN"], markers=[])
        traces = [Trace(row)]
        self.assertEqual(production_marker_score(traces), 0.0)

    def test_production_score_is_set_union_not_sum(self):
        rows = [
            make_row(trace_index=0, features=["HOLD_WITHOUT_LOAN"], markers=["HOLD_WITHOUT_LOAN"]),
            make_row(trace_index=1, features=["HOLD_WITHOUT_LOAN"], markers=["HOLD_WITHOUT_LOAN"]),
        ]
        traces = [Trace(r) for r in rows]
        # 1 of 6 production features hit, regardless of how many traces repeat it
        self.assertAlmostEqual(production_marker_score(traces), 100.0 / 6.0)

    def test_production_features_list_has_six_entries(self):
        self.assertEqual(len(PRODUCTION_FEATURES), 6)


class PoolIsolationTests(unittest.TestCase):
    def test_no_cross_pool_leakage_in_aggregation(self):
        _, traces_by_file = load_traces()
        pools = list(traces_by_file.items())
        # Selecting from pool A must never be able to pick a trace from pool B
        pool_a_name, pool_a = pools[0]
        pool_b_name, pool_b = pools[1]
        ens, _ = select_by(pool_a, breadth)
        for t in ens:
            self.assertEqual(t.trace_file, pool_a_name)
            self.assertNotEqual(t.trace_file, pool_b_name)

    def test_aggregation_unit_is_pool_not_overlapping_ensemble(self):
        """Regression guard for the pseudo-replication mistake Phase 7 flagged:
        confirm there are exactly 9 aggregation rows (one per pool), never
        252*9 (one per enumerated ensemble)."""
        _, traces_by_file = load_traces()
        self.assertEqual(len(traces_by_file), 9)
        # a correct aggregation produces exactly one D_mutant value per pool
        per_pool_values = []
        for pool in traces_by_file.values():
            ens, _ = select_by(pool, breadth)
            per_pool_values.append(D_mutant(ens))
        self.assertEqual(len(per_pool_values), 9)


class RandomSamplingSanityTests(unittest.TestCase):
    def test_uniform_random_choice_covers_the_space_at_large_n(self):
        import random
        pool = [Trace(make_row(trace_index=i)) for i in range(10)]
        combos = list(all_ensembles(pool, 5))
        rng = random.Random(0)
        seen = set()
        for _ in range(5000):
            combo = rng.choice(combos)
            seen.add(frozenset(t.id for t in combo))
        # with 5000 draws over 252 possibilities, expect the large majority seen
        self.assertGreater(len(seen), 200)

    def test_fixed_seed_is_reproducible(self):
        import random
        pool = [Trace(make_row(trace_index=i)) for i in range(10)]
        combos = list(all_ensembles(pool, 5))
        a = random.Random(42).choice(combos)
        b = random.Random(42).choice(combos)
        self.assertEqual(set(t.id for t in a), set(t.id for t in b))


if __name__ == "__main__":
    unittest.main()
