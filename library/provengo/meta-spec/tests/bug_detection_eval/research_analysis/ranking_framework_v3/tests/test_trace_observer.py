"""Pure-logic unit tests for trace_observer.py -- no SUT involved."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from trace_observer import (  # noqa: E402
    TraceObserver, entity_key_from_plain_number, entity_key_from_placeholder, entity_key_from_url_path,
)


def ev(method, url, params=None):
    return {"data": {"lib": "REST", "method": method, "url": f"http://h/{url}".replace("http://h//", "http://h/"), "parameters": params or {}}}


def test_entity_key_from_plain_number():
    assert entity_key_from_plain_number(3, "BOOK") == "BOOK3"
    assert entity_key_from_plain_number(3.0, "BOOK") == "BOOK3"
    assert entity_key_from_plain_number(1000000003, "BOOK") is None  # nonexistent marker
    assert entity_key_from_plain_number(0, "BOOK") is None
    assert entity_key_from_plain_number(None, "BOOK") is None
    assert entity_key_from_plain_number("not-a-number", "BOOK") is None
    assert entity_key_from_plain_number(True, "BOOK") is None  # bool must not be treated as 1


def test_entity_key_from_placeholder():
    assert entity_key_from_placeholder("@{BOOK4}") == "BOOK4"
    assert entity_key_from_placeholder("4") is None
    assert entity_key_from_placeholder(4) is None
    assert entity_key_from_placeholder(None) is None


def test_entity_key_from_url_path():
    assert entity_key_from_url_path("/loans/@{USER1}/@{BOOK2}") == ["USER1", "BOOK2"]
    assert entity_key_from_url_path("/books/@{BOOK3}") == ["BOOK3"]
    assert entity_key_from_url_path("/books/1000000003") == []  # raw nonexistent int, no placeholder


def test_lifecycle_created_and_deleted():
    events = [
        ev("POST", "books", {"id": 1}),       # idx0 create BOOK1
        ev("DELETE", "books/@{BOOK1}", {}),   # idx1 delete BOOK1
    ]
    obs = TraceObserver(events)
    assert obs.alive_at("BOOK1", 0) is True
    assert obs.alive_at("BOOK1", 1) is False
    assert obs.deleted_before("BOOK1", 1) is True
    assert obs.deleted_before("BOOK1", 0) is False


def test_lifecycle_recreate_after_delete():
    events = [
        ev("POST", "books", {"id": 1}),       # idx0 create BOOK1
        ev("DELETE", "books/@{BOOK1}", {}),   # idx1 delete BOOK1
        ev("POST", "books", {"id": 1}),       # idx2 a NEW book reusing id 1 (id reuse scenario)
    ]
    obs = TraceObserver(events)
    assert obs.alive_at("BOOK1", 0) is True
    assert obs.alive_at("BOOK1", 1) is False
    assert obs.alive_at("BOOK1", 2) is True  # recreated


def test_find_by_method_and_suffix_with_bounds():
    events = [
        ev("POST", "loans", {"userId": 1, "bookId": 2}),
        ev("GET", "loans", {"userId": "@{USER1}"}),
        ev("GET", "loans", {}),
    ]
    obs = TraceObserver(events)
    assert obs.find("GET", "/loans") == [1, 2]
    assert obs.find("GET", "/loans", after=1) == [2]
    assert obs.find("GET", "/loans", before=2) == [1]


def test_read_vs_write_param_key_different_encodings():
    events = [
        ev("POST", "loans", {"userId": 1, "bookId": 2}),
        ev("GET", "loans", {"userId": "@{USER1}", "bookId": "@{BOOK2}"}),
    ]
    obs = TraceObserver(events)
    assert obs.write_param_key(0, "userId", "USER") == "USER1"
    assert obs.write_param_key(0, "bookId", "BOOK") == "BOOK2"
    assert obs.read_param_key(1, "userId") == "USER1"
    assert obs.read_param_key(1, "bookId") == "BOOK2"
    # cross-wise lookups must NOT accidentally match (different encodings, deliberately kept apart)
    assert obs.write_param_key(1, "userId", "USER") is None
    assert obs.read_param_key(0, "userId") is None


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
