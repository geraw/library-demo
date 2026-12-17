"""Stage 4.46: precise B1 funnel classifier, ported directly from mutants.py's own state
transitions (add_hold/add_loan/delete_hold/delete_loan), not a weak structural proxy.

Processes one trace's REST events in order. Only POST/DELETE on /loans and /holds matter for B1.
A generated (not-yet-replayed) trace carries the model's own declared `expectedResponseCodes` as
the healthy-SUT's intended outcome for each call (same signal CTD/F2/F3/F5 already rely on) - this
simulator trusts that for the HEALTHY arm, and independently re-derives what the B1-faulty state
machine would do, flagging any point where the two diverge (the real, non-proxy "confirmed B1
structural opportunity" signal).
"""
import json


def _route(ev):
    d = ev.get("data", {})
    if d.get("lib") != "REST":
        return None
    method = d.get("method")
    url = d.get("url", "")
    try:
        path = "/" + url.split("://")[1].split("/", 1)[1].split("?")[0]
    except (IndexError, KeyError):
        return None
    p = d.get("parameters") or {}
    codes = d.get("expectedResponseCodes") or []
    success = any(isinstance(c, (int, float)) and 200 <= c < 300 for c in codes)
    if method == "POST" and path == "/holds":
        return ("add_hold", success, p.get("userId"), p.get("bookId"), p.get("id"))
    if method == "DELETE" and path.startswith("/holds/"):
        return ("delete_hold", success, p.get("userId"), p.get("bookId"), p.get("id"))
    if method == "POST" and path == "/loans":
        return ("add_loan", success, p.get("userId"), p.get("bookId"), None)
    if method == "DELETE" and path.startswith("/loans/"):
        return ("delete_loan", success, p.get("userId"), p.get("bookId"), None)
    return None


def classify(trace):
    """Returns a dict of funnel flags plus a list of confirmed-divergence event indices."""
    flags = {
        "two_holder": False, "full_conjunction": False, "ticket_formation": False,
        "handoff": False, "full_manifestation": False,
    }
    divergences = []

    # Per-mode state. healthy and b1 share holds/loans bookkeeping (identical in both arms);
    # only `tickets[*]['owner']` and `blocked` differ, because only add_loan's hand-off
    # assignment and B1-only reject guard are mode-divergent (verified directly against
    # mutants.py's add_loan/add_hold/delete_hold source).
    holds_by_id = {}          # holdId -> (userId, bookId)
    active_holds = {}         # bookId -> set(userId)
    active_loan = {}          # bookId -> userId
    tickets = {}              # bookId -> {owner_h, owner_b1, next, holders, handed}
    blocked_h = {}            # bookId -> owner  (healthy; vestigial, never enforced)
    blocked_b1 = {}           # bookId -> owner  (B1; enforced)

    def live_loan_user(user):
        return any(v == user for v in active_loan.values())

    for idx, ev in enumerate(trace):
        r = _route(ev)
        if r is None:
            continue
        kind, success, u, b, extra = r
        if kind == "add_hold":
            if not success:
                continue
            hold_id = extra
            active_holds.setdefault(b, set()).add(u)
            if hold_id is not None:
                holds_by_id[hold_id] = (u, b)
            loan_user = active_loan.get(b)
            waiting = {x for x in active_holds[b] if loan_user is None or x != loan_user}
            if len(active_holds[b]) >= 2:
                flags["two_holder"] = True
            if loan_user is not None and len(waiting) > 1:
                flags["full_conjunction"] = True
                if b not in tickets:
                    tickets[b] = {"owner_h": loan_user, "owner_b1": loan_user,
                                  "next": None, "handed": False}
                    flags["ticket_formation"] = True

        elif kind == "delete_hold":
            if not success:
                continue
            hold_id = extra
            info = holds_by_id.pop(hold_id, None)
            if info is None:
                continue
            hu, hb = info
            active_holds.get(hb, set()).discard(hu)
            t = tickets.get(hb)
            if t is not None:
                if hb not in active_loan and active_holds.get(hb):
                    t["next"] = hu
                if not active_holds.get(hb):
                    for mode, owners, blocked in (("h", t["owner_h"], blocked_h),
                                                   ("b1", t["owner_b1"], blocked_b1)):
                        if t["handed"] and live_loan_user(owners):
                            blocked[hb] = owners
                            flags["full_manifestation"] = True
                    tickets.pop(hb, None)

        elif kind == "add_loan":
            # B1-only stale-occupancy reject guard (fires BEFORE hand-off bookkeeping, and
            # skips it entirely - mirrors mutants.py's early `return ... 400`).
            b1_owner = blocked_b1.get(b)
            b1_rejects = (b1_owner is not None and live_loan_user(b1_owner) and b1_owner != u)
            if b1_rejects and success:
                # Declared/healthy outcome says this create succeeds, but the B1 state
                # machine would reject it on the stale marker -> genuine divergence.
                divergences.append(idx)
                # B1 arm: rejected, no hand-off, no loan recorded for B1's own bookkeeping
                # (healthy arm still proceeds normally below).
            if not success:
                continue
            active_loan[b] = u
            t = tickets.get(b)
            if t is not None and t["next"] == u:
                t["owner_h"] = u                      # healthy transfers ownership
                # B1 skips: t["owner_b1"] left unchanged (the actual bug).
                t["next"] = None
                t["handed"] = True
                flags["handoff"] = True

        elif kind == "delete_loan":
            if not success:
                continue
            if active_loan.get(b) == u:
                active_loan.pop(b, None)
            for d in (blocked_h, blocked_b1):
                for bk, owner in list(d.items()):
                    if owner == u:
                        d.pop(bk, None)

    flags["confirmed_b1_structural"] = len(divergences) > 0
    flags["divergence_indices"] = divergences
    return flags


def classify_population(traces):
    agg = {"total": len(traces), "two_holder": 0, "full_conjunction": 0, "ticket_formation": 0,
           "handoff": 0, "full_manifestation": 0, "confirmed_b1_structural": 0}
    per_trace = []
    for t in traces:
        f = classify(t)
        per_trace.append(f)
        for k in ("two_holder", "full_conjunction", "ticket_formation", "handoff",
                  "full_manifestation", "confirmed_b1_structural"):
            if f[k]:
                agg[k] += 1
    return agg, per_trace


if __name__ == "__main__":
    import sys
    with open(sys.argv[1], encoding="utf-8") as f:
        traces = json.load(f)
    agg, _ = classify_population(traces)
    print(json.dumps(agg, indent=2))
