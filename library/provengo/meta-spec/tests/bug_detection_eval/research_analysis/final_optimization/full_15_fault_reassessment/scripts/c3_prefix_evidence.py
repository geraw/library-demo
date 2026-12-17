"""Recover positive C3 witnesses from archived diagnostics without assigning verdicts."""

from urllib.parse import urlsplit


def _body(event, method, status):
    if (not event or event.get("infra_error") is not None
            or event.get("method") != method or event.get("actual_status") != status):
        return None
    body = event.get("actual_body")
    return body if isinstance(body, dict) else None


def confirmed_c3_prefixes(row):
    """Return distinct witnessed create/read pairs from an incomplete C3 trace.

    Missing evidence yields no positive witness. This function never assigns
    a negative or changes the trace or ensemble status.
    """
    if row.get("fault_id") != "C3" or row.get("status") != "REPLAY_ERROR":
        return []
    healthy, mutant = row["healthy"], row["mutant"]
    if healthy.get("outcome") != "COMPLETED" or mutant.get("outcome") != "REPLAY_ERROR":
        return []
    ledgers = [{event["index"]: event for event in arm["events"]} for arm in (healthy, mutant)]
    h_events, f_events = ledgers
    confirmed = {}
    for candidate in row["candidates"]:
        create, read = candidate["create_idx"], candidate["read_idx"]
        if not create < read <= mutant.get("last_completed_rest_index", -1):
            continue
        key = candidate["third_book"]
        h_create, f_create = h_events.get(create), f_events.get(create)
        h_read, f_read = h_events.get(read), f_events.get(read)
        hc, fc = _body(h_create, "POST", 201), _body(f_create, "POST", 201)
        hr, fr = _body(h_read, "GET", 200), _body(f_read, "GET", 200)
        if not all((hc, fc, hr, fr)):
            continue
        healthy_id, mutant_id, title = hc.get("id"), fc.get("id"), hc.get("title")
        if (type(healthy_id) is not int or type(mutant_id) is not int or not title
                or fc.get("title") != title
                or (h_create.get("sent_body") or {}).get("title") != title
                or (f_create.get("sent_body") or {}).get("title") != title
                or urlsplit(h_create["url"]).path != "/books"
                or urlsplit(f_create["url"]).path != "/books"
                or hr != hc or fr.get("id") != mutant_id
                or h_create.get("captured_id_mapping", {}).get(key) != healthy_id
                or f_create.get("captured_id_mapping", {}).get(key) != mutant_id
                or urlsplit(h_read["url"]).path != f"/books/{healthy_id}"
                or urlsplit(f_read["url"]).path != f"/books/{mutant_id}"):
            continue
        if any(event.get("method") == "DELETE" and event.get("actual_status") == 200
               and urlsplit(event["url"]).path == f"/books/{mutant_id}"
               for index, event in f_events.items() if create < index < read):
            continue
        for index, event in f_events.items():
            if index >= create or urlsplit(event["url"]).path != "/books":
                continue
            old = _body(event, "POST", 201)
            if not old or old != fr or old.get("title") == title:
                continue
            # The preceding incarnation must still have existed when the ID
            # was reissued. A delete/recreate of a free ID is a different case.
            if any(e.get("method") == "DELETE" and e.get("actual_status") == 200
                   and urlsplit(e["url"]).path == f"/books/{mutant_id}"
                   for j, e in f_events.items() if index < j < create):
                continue
            confirmed[create, read] = {
                "prior_create_idx": index, "create_idx": create, "read_idx": read,
                "mutant_id": mutant_id, "healthy_id": healthy_id,
                "expected_title": title, "mutant_title": fr["title"],
            }
            break
    return list(confirmed.values())
