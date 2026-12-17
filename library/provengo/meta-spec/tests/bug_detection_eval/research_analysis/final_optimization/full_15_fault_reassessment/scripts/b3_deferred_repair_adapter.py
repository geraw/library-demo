"""Stage 3.6: generic FINDER/DETECTOR for B3's SECOND trigger path (the `delete_loan` handler's
`pending_repairs`/superseded mechanism, `mutants.py` lines 143-155) -- independent of the
`delete_hold`-branch mechanism (line 162) that `STAGE_3_5_B3_ACTIVATION.md` proved is
self-defeating on its own. That proof is still correct for the branch it covers; it simply did
not examine this second branch, which this module targets.

Rather than track only pos/pins directly, this mirrors the REAL bookkeeping state machine
(positions, pins, pending_repairs) from `mutants.py::rebuild_positions`/`add_loan`/`delete_loan`
exactly, over an abstract REST event stream (any Provengo trace, using the same placeholder-key
convention as `trace_observer.py`). This makes it a genuine pattern FINDER (works over any trace,
not just the one hand-derived 17-step sequence in `b3_deferred_repair_chain.py`), and the
DETECTOR assertion is the same empirically-validated shape: whether the simulated "buggy" position
used by a given DELETE /holds/<id> event differs from the true current index of that hold at that
moment -- i.e., whether B3's bug, if active, would delete the wrong hold at that point.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
RESEARCH_ANALYSIS = HERE.parents[2]
V3_SRC = RESEARCH_ANALYSIS / "ranking_framework_v3" / "src"
sys.path.insert(0, str(V3_SRC))
from trace_observer import TraceObserver  # noqa: E402


class _Sim:
    """Mirrors mutants.py's positions/pins/pending_repairs bookkeeping for B3's delete_loan
    branch. Holds are tracked as a list of keys (insertion order = m.holds order); deletions
    remove-by-key (never by stale index) so this simulator's own `holds` list always reflects the
    TRUE state -- the "bug" is only ever applied to the separate `buggy_positions` shadow map,
    never to this ground truth."""

    def __init__(self):
        self.holds: List[str] = []            # true order, by HOLD key
        self.hold_owner: Dict[str, str] = {}   # HOLD key -> USER key
        self.hold_book: Dict[str, str] = {}    # HOLD key -> BOOK key
        self.user_loan_book: Dict[str, str] = {}  # USER key -> BOOK key (current loan), if any
        self.positions: Dict[str, int] = {}    # HOLD key -> recorded true-tracking position
        self.buggy_positions: Dict[str, int] = {}  # HOLD key -> position as B3 would record it
        self.pins: set = set()
        self.pending_repairs: Dict[str, Dict[str, Any]] = {}

    def _grouped_users(self) -> set:
        by_user: Dict[str, set] = {}
        for h in self.holds:
            by_user.setdefault(self.hold_owner[h], set()).add(self.hold_book[h])
        return {u for u, books in by_user.items() if len(books) > 1}

    def rebuild(self):
        grouped = self._grouped_users()
        pinned = {u for u in self.user_loan_book} & grouped
        for i, h in enumerate(self.holds):
            u = self.hold_owner[h]
            # ground truth (what mutants.py *should* always reflect, via rebuild_positions alone):
            if u not in pinned:
                self.positions[h] = i
                self.buggy_positions[h] = i
            else:
                self.positions.setdefault(h, i)
                self.buggy_positions.setdefault(h, i)
        self.pins = pinned

    def add_hold(self, h, u, b):
        self.holds.append(h)
        self.hold_owner[h] = u
        self.hold_book[h] = b
        self.positions[h] = len(self.holds) - 1
        self.buggy_positions[h] = len(self.holds) - 1
        self.rebuild()

    def delete_hold_true(self, h):
        """Remove by key -- this is what the SUT (healthy or faulty) actually does underneath;
        B3's bug only affects which position number get used by the FAULTY branch's own
        `m.holds=[... if i!=pos]` -- it does not change our ground-truth bookkeeping here."""
        if h in self.holds:
            self.holds.remove(h)
        self.positions.pop(h, None)
        self.buggy_positions.pop(h, None)
        self.rebuild()

    def add_loan(self, u, b):
        if u in self.pending_repairs:
            self.pending_repairs[u]["superseded"] = True
        self.user_loan_book[u] = b
        self.rebuild()

    def delete_loan(self, u, b):
        if self.user_loan_book.get(u) != b:
            return
        old_pins = set(self.pins)
        stale = {h: self.buggy_positions.get(h) for h in self.holds
                 if self.hold_owner.get(h) == u and u in old_pins}
        del self.user_loan_book[u]
        self.rebuild()
        if stale and self.pins:
            self.pending_repairs.setdefault(u, {"positions": dict(stale), "superseded": False})
        if not self.pins and self.pending_repairs:
            for repair in self.pending_repairs.values():
                if repair["superseded"]:
                    self.buggy_positions.update(repair["positions"])
            self.pending_repairs.clear()

    def check_delete_hold(self, h) -> Optional[Dict[str, Any]]:
        """Returns a divergence record if B3's gate would fire with a WRONG position right now,
        i.e. before this hold is actually removed."""
        if h not in self.holds:
            return None
        u = self.hold_owner[h]
        buggy_pos = self.buggy_positions.get(h)
        true_idx = self.holds.index(h)
        if u not in self.pins and buggy_pos is not None and buggy_pos != true_idx:
            if 0 <= buggy_pos < len(self.holds):
                wrong_victim = self.holds[buggy_pos]
                return {"target": h, "buggy_pos": buggy_pos, "true_idx": true_idx,
                        "wrong_victim_if_faulty": wrong_victim}
        return None


def find_b3_deferred_repair_candidates(obs: TraceObserver) -> List[Dict[str, Any]]:
    sim = _Sim()
    out: List[Dict[str, Any]] = []
    for i, ev in enumerate(obs.events):
        d = ev.get("data") or {}
        method = d.get("method")
        url = (d.get("url") or "").split("?")[0]

        # Rejected model requests are observations, not changes to the relationship graph.
        expected = d.get("expectedResponseCodes")
        if method in ("POST", "DELETE") and expected != ([201] if method == "POST" else [200]):
            continue

        if method == "POST" and url.rstrip("/").endswith("/holds"):
            u = obs.write_param_key(i, "userId", "USER")
            b = obs.write_param_key(i, "bookId", "BOOK")
            hk = obs.write_param_key(i, "id", "HOLD")
            if u and b and hk:
                sim.add_hold(hk, u, b)

        elif method == "POST" and url.rstrip("/").endswith("/loans"):
            u = obs.write_param_key(i, "userId", "USER")
            b = obs.write_param_key(i, "bookId", "BOOK")
            if u and b:
                sim.add_loan(u, b)

        elif method == "DELETE" and "/loans/" in url:
            keys = obs.path_keys(i)
            if len(keys) == 2:
                sim.delete_loan(keys[0], keys[1])

        elif method == "DELETE" and "/holds/" in url:
            keys = obs.path_keys(i)
            if len(keys) == 1 and keys[0].startswith("HOLD"):
                h = keys[0]
                divergence = sim.check_delete_hold(h)
                if divergence is not None:
                    divergence["event_idx"] = i
                    out.append(divergence)
                sim.delete_hold_true(h)

    for cand in out:
        cand["read_idx"] = None
        for i in range(cand["event_idx"] + 1, len(obs.events)):
            data = obs.events[i].get("data") or {}
            if data.get("method") in {"POST", "DELETE", "PUT", "PATCH"}:
                break
            path, _, query = (data.get("url") or "").partition("?")
            if (data.get("method") == "GET" and path.rstrip("/").endswith("/holds")
                    and not query and not (data.get("parameters") or {}).get("q")):
                cand["read_idx"] = i
                break
    return out


def _log_body_at(log, idx: int):
    for entry in log:
        if entry.index == idx and entry.classification == "replayed":
            return entry.detail.get("actual_body")
    return None


def _b3_deferred_repair_detected(trace, healthy, faulty, cand) -> Optional[bool]:
    """healthy: `target` is gone, `wrong_victim_if_faulty` survives. faulty (B3 active): the
    reverse -- `target` survives, `wrong_victim_if_faulty` is gone instead. Same comparison shape
    as `_b2_chain_detected`, applied to the /holds observation point instead of /loans."""
    ridx = cand.get("read_idx")
    if ridx is None:
        return None
    # Mutant and reference statuses must support the path reconstructed by the finder.
    # A transport-successful response alone does not establish the modeled state.
    for arm in (healthy, faulty):
        statuses = {entry.index: entry.detail.get("actual_status") for entry in arm["log"]
                    if entry.classification == "replayed"}
        if statuses.get(ridx) != 200:
            return None
        for index, event in enumerate(trace[:ridx]):
            data = event.get("data") or {}
            if data.get("method") in {"POST", "DELETE", "PUT", "PATCH"}:
                expected = data.get("expectedResponseCodes")
                if not expected or statuses.get(index) not in expected:
                    return None
    h_body, f_body = _log_body_at(healthy["log"], ridx), _log_body_at(faulty["log"], ridx)
    if not isinstance(h_body, list) or not isinstance(f_body, list):
        return None
    # real SUT-assigned ids differ per replay -- resolve via each replay's own id_map, exactly as
    # the existing B6-style adapter does (state_fault_adapters.py ~line 119), never by raw number.
    target_h = healthy["id_map"].get(cand["target"])
    target_f = faulty["id_map"].get(cand["target"])
    victim_h = healthy["id_map"].get(cand["wrong_victim_if_faulty"])
    victim_f = faulty["id_map"].get(cand["wrong_victim_if_faulty"])
    if None in (target_h, target_f, victim_h, victim_f):
        return None

    def _present(body, real_id):
        return any(isinstance(r, dict) and r.get("id") == real_id for r in body)

    healthy_correct = (not _present(h_body, target_h)) and _present(h_body, victim_h)
    if not healthy_correct:
        return None
    target_survives = _present(f_body, target_f)
    victim_survives = _present(f_body, victim_f)
    if target_survives and not victim_survives:
        return True
    if not target_survives and victim_survives:
        return False
    return None


if __name__ == "__main__":
    import json
    from pathlib import Path as _P

    corpus_root = RESEARCH_ANALYSIS.parent  # bug_detection_eval
    hits = []
    scanned = 0
    for pool_path in corpus_root.rglob("*.json"):
        sp = str(pool_path)
        if "node_modules" in sp or "full_15_fault_reassessment" in sp:
            continue
        try:
            data = json.loads(pool_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        traces = data if isinstance(data, list) else data.get("traces") if isinstance(data, dict) else None
        if not isinstance(traces, list):
            continue
        for ti, tr in enumerate(traces):
            events = tr.get("events") if isinstance(tr, dict) else tr
            if not isinstance(events, list) or not events:
                continue
            scanned += 1
            try:
                obs = TraceObserver(events)
                cands = find_b3_deferred_repair_candidates(obs)
            except Exception:
                continue
            if cands:
                hits.append({"pool": str(pool_path), "trace": ti, "candidates": cands})
    print(f"scanned {scanned} traces; {len(hits)} with genuine B3-deferred-repair divergence")
    out_path = HERE.parent / "data" / "b3_deferred_repair_corpus_scan.json"
    out_path.write_text(json.dumps({"scanned": scanned, "hits": hits}, indent=2, default=str), encoding="utf-8")
    print("wrote", out_path)
