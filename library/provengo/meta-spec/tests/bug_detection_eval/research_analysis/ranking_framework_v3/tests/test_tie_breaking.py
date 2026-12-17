import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from tie_breaking import (  # noqa: E402
    canonicalize, strategy_a_original, strategy_b_deterministic, strategy_c_seeded_random,
    strategy_d_secondary_objective, exact_ties_only, complementary_diversity_score, trace_entity_touch_set,
)


def test_canonicalize_order_independent():
    assert canonicalize(["t3", "t1", "t2"]) == canonicalize(["t2", "t3", "t1"]) == ("t1", "t2", "t3")


def test_strategy_a_returns_first_untouched():
    discovered = [("t2", "t1"), ("t3", "t4")]
    assert strategy_a_original(discovered) == ("t2", "t1")


def test_strategy_b_deterministic_and_reproducible():
    tied = [("t3", "t4"), ("t1", "t2"), ("t2", "t5")]
    assert strategy_b_deterministic(tied) == ("t1", "t2")
    assert strategy_b_deterministic(list(reversed(tied))) == ("t1", "t2")  # order-independent


def test_strategy_c_same_seed_same_choice():
    tied = [("t1",), ("t2",), ("t3",)]
    a = strategy_c_seeded_random(tied, seed=42)
    b = strategy_c_seeded_random(tied, seed=42)
    assert a == b


def test_strategy_c_different_seeds_can_differ():
    tied = [("t1",), ("t2",), ("t3",), ("t4",), ("t5",)]
    choices = {strategy_c_seeded_random(tied, seed=s) for s in range(20)}
    assert len(choices) > 1, "20 different seeds all picking the same ensemble would be suspicious"


def test_exact_ties_only_default_strict():
    scored = [("A", 10.0), ("B", 10.0), ("C", 9.999999)]
    assert set(exact_ties_only(scored)) == {"A", "B"}


def test_exact_ties_only_with_tolerance():
    scored = [("A", 10.0), ("B", 9.9999999999)]
    assert exact_ties_only(scored, tolerance=0.0) == ["A"]
    assert set(exact_ties_only(scored, tolerance=1e-6)) == {"A", "B"}


def _rest(method, path, params=None):
    return {"data": {"lib": "REST", "method": method, "url": f"http://x/{path}", "parameters": params or {}}}


def test_trace_entity_touch_set():
    trace = [_rest("POST", "users", {"id": 1}), _rest("GET", "books/@{BOOK2}")]
    keys = trace_entity_touch_set(trace)
    assert keys == {"USER1", "BOOK2"}


def test_complementary_diversity_identical_traces_is_zero():
    t = [_rest("POST", "users", {"id": 1}), _rest("POST", "books", {"id": 2})]
    score = complementary_diversity_score([t, list(t)])
    assert score == 0.0


def test_complementary_diversity_disjoint_traces_is_one():
    t1 = [_rest("POST", "users", {"id": 1})]
    t2 = [_rest("POST", "books", {"id": 2})]
    score = complementary_diversity_score([t1, t2])
    assert score == 1.0


def test_strategy_d_picks_highest_secondary_with_deterministic_fallback():
    tied = [("t1", "t2"), ("t3", "t4"), ("t5", "t6")]
    scores = {("t1", "t2"): 0.5, ("t3", "t4"): 0.9, ("t5", "t6"): 0.9}
    # t3,t4 and t5,t6 tie on secondary score -> fall back to deterministic (lexicographically smallest)
    assert strategy_d_secondary_objective(tied, scores) == ("t3", "t4")


if __name__ == "__main__":
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    failures = 0
    for t in tests:
        try:
            t()
            print(f"PASS {t.__name__}")
        except AssertionError as e:
            failures += 1
            print(f"FAIL {t.__name__}: {e}")
    print(f"\n{len(tests) - failures}/{len(tests)} passed")
    sys.exit(1 if failures else 0)
