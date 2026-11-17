"""
Phase 11B focused tests: the new 5-mutant / 4-family schema (ranking_core_11b.py),
the real phase11b_detection_matrix.json join, and a regression guard confirming the
reused scoring/selection functions (ranking_core.py, unmodified this phase) still
behave identically. Synthetic fixtures only where noted -- not treated as research
observations.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ranking_core_11b as rc11b  # noqa: E402
from ranking_core import L_vector, B_value, breadth, total_repeated, select_by, tiebreak_key_primary  # noqa: E402


class SchemaAndFamilyTests(unittest.TestCase):
    def test_mutants_list_has_five(self):
        self.assertEqual(rc11b.MUTANTS, ["M1", "M2", "M3", "M4", "M5"])

    def test_families_m2_m3_collapse_m5_distinct(self):
        self.assertEqual(rc11b.FAMILIES["F2_deletion_guard"], ["M2", "M3"])
        self.assertEqual(rc11b.FAMILIES["F4_referential_integrity"], ["M5"])
        self.assertEqual(len(rc11b.FAMILIES), 4)

    def test_D_family_collapses_M2_M3(self):
        class Fake:
            def __init__(self, detected):
                self.mutant_detected = {m: (m in detected) for m in rc11b.MUTANTS}
        # M2 and M3 both detected by distinct traces -> still only 1 family (F2)
        t1, t2 = Fake({"M2"}), Fake({"M3"})
        self.assertEqual(rc11b.D_family([t1, t2]), 1)
        self.assertEqual(rc11b.D_mutant([t1, t2]), 2)

    def test_D_family_M5_is_separate_from_M2_M3(self):
        class Fake:
            def __init__(self, detected):
                self.mutant_detected = {m: (m in detected) for m in rc11b.MUTANTS}
        t1, t2 = Fake({"M2"}), Fake({"M5"})
        self.assertEqual(rc11b.D_family([t1, t2]), 2)

    def test_max_D_mutant_is_five_max_D_family_is_four(self):
        class Fake:
            def __init__(self, detected):
                self.mutant_detected = {m: (m in detected) for m in rc11b.MUTANTS}
        t_all = Fake(set(rc11b.MUTANTS))
        self.assertEqual(rc11b.D_mutant([t_all]), 5)
        self.assertEqual(rc11b.D_family([t_all]), 4)


class RealMatrixJoinTests(unittest.TestCase):
    """Real-schema test against the actual phase11b_detection_matrix.json, not a
    synthetic fixture -- confirms the join and loader work against real output."""

    @classmethod
    def setUpClass(cls):
        cls.data, cls.traces_by_file = rc11b.load_traces()

    def test_five_pools_ten_traces_each(self):
        self.assertEqual(len(self.traces_by_file), 5)
        for fn, traces in self.traces_by_file.items():
            self.assertEqual(len(traces), 10, fn)

    def test_stable_id_join_not_row_position(self):
        for fn, traces in self.traces_by_file.items():
            ids = [t.id for t in traces]
            self.assertEqual(len(ids), len(set(ids)), f"duplicate trace id in {fn}")
            indices = sorted(t.trace_index for t in traces)
            self.assertEqual(indices, list(range(10)))

    def test_every_trace_has_all_five_mutant_classifications(self):
        for traces in self.traces_by_file.values():
            for t in traces:
                self.assertEqual(set(t.mutant_detected.keys()), set(rc11b.MUTANTS))

    def test_no_invalid_baseline_rows_silently_dropped(self):
        # Confirms total row count (50) matches 5 pools x 10 traces -- if any trace
        # had been silently dropped for an invalid baseline, this would be < 50.
        total = sum(len(v) for v in self.traces_by_file.values())
        self.assertEqual(total, 50)


class ReusedScoringRegressionTests(unittest.TestCase):
    """Confirms ranking_core.py's scoring/selection functions (imported unmodified
    from Phase 11A) produce identical results when applied via the 11B loader --
    i.e. this phase extended the mutant/family schema without touching the frozen
    ranking formula itself."""

    def test_select_by_ignores_mutant_field_entirely(self):
        _, traces_by_file = rc11b.load_traces()
        pool = next(iter(traces_by_file.values()))

        def score_A(e):
            return (L_vector(e), B_value(e))

        ens_before, _ = select_by(pool, score_A, tiebreak_key_primary)
        ids_before = set(t.id for t in ens_before)

        # Flip every mutant_detected flag and confirm the SAME ensemble is selected --
        # selection must be computed from coverage alone, never from detection data.
        for t in pool:
            for m in rc11b.MUTANTS:
                t.mutant_detected[m] = not t.mutant_detected[m]

        ens_after, _ = select_by(pool, score_A, tiebreak_key_primary)
        ids_after = set(t.id for t in ens_after)
        self.assertEqual(ids_before, ids_after)

        # restore (avoid polluting other tests if run in the same process/order)
        for t in pool:
            for m in rc11b.MUTANTS:
                t.mutant_detected[m] = not t.mutant_detected[m]

    def test_exhaustive_enumeration_count_is_252(self):
        from ranking_core import all_ensembles
        _, traces_by_file = rc11b.load_traces()
        pool = next(iter(traces_by_file.values()))
        count = sum(1 for _ in all_ensembles(pool, 5))
        self.assertEqual(count, 252)


class PoolIsolationRegressionTests(unittest.TestCase):
    def test_no_cross_pool_leakage(self):
        _, traces_by_file = rc11b.load_traces()
        all_ids = []
        for fn, traces in traces_by_file.items():
            for t in traces:
                self.assertEqual(t.trace_file, fn)
                all_ids.append(t.id)
        self.assertEqual(len(all_ids), len(set(all_ids)))


if __name__ == "__main__":
    unittest.main()
