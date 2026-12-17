"""Serializable replay observations. This module makes no fault decisions."""

import hashlib
import json
import re
from urllib.parse import urlsplit


def trace_identity(trace):
    return hashlib.sha256(json.dumps(trace, sort_keys=True).encode()).hexdigest()[:16]


class ReplayObservation:
    def __init__(self):
        self.data = {"events": [], "outcome": "NOT_EVALUATED"}

    def capture(self, driver, events, url):
        # Use the same engine and fresh collectors as replay_full_trace. Owning
        # the collectors also preserves observations on exceptions other than
        # UnmappedIdError and UnsupportedEventError.
        log, bindings, checks = [], {}, []
        try:
            return driver._replay_full_trace_inner(events, url, bindings, log, checks)
        except Exception as error:
            if isinstance(error, (driver.UnmappedIdError, driver.UnsupportedEventError)):
                error.partial_log = log
                error.partial_id_map = dict(bindings)
                error.partial_checks = checks
            self.data.update(exception_type=type(error).__name__, exception_text=str(error))
            if isinstance(error, driver.UnmappedIdError):
                match = re.fullmatch(r"Unmapped placeholder referenced: (.+)", str(error))
                if match:
                    key = match[1]
                    consumer = len(log)
                    producers = [
                        i for i, event in enumerate(events[:consumer])
                        if self._binding_for(driver, event) == key
                    ]
                    self.data.update(
                        missing_binding=key,
                        producer_event_indices=producers,
                        consumer_event_index=consumer,
                        consumer_request=self._request(events[consumer]),
                    )
            raise
        finally:
            self.data["events"] = [
                {"index": entry.index, **entry.detail,
                 "modeled_request": self._request(events[entry.index])}
                for entry in log if entry.classification == "replayed"
            ]
            self.data["last_completed_rest_index"] = next(
                (entry.index for entry in reversed(log)
                 if entry.classification == "replayed" and entry.detail.get("infra_error") is None),
                None,
            )
            self.data["issued_bindings"] = dict(bindings)
            self.data["status_expectation_mismatches"] = [
                check.index for check in checks if check.match is False
            ]

    @staticmethod
    def _binding_for(driver, event):
        request = event.get("data", {})
        url = request.get("url")
        if request.get("method") != "POST" or not isinstance(url, str):
            return None
        entity = driver.ENTITY_TYPE_BY_PATH.get(urlsplit(url).path)
        local_id = (request.get("parameters") or {}).get("id")
        if entity and local_id is not None:
            return f"{entity}{local_id}"
        return None

    @staticmethod
    def _request(event):
        data = event["data"]
        return {key: data[key] for key in ("method", "url", "parameters", "body", "expectedResponseCodes")
                if key in data}

    def finish(self, result, error=None):
        failure = error or (result or {}).get("infra_error")
        self.data["outcome"] = "COMPLETED" if result and result.get("ok") and not error else "REPLAY_ERROR"
        if failure:
            self.data["error"] = failure
        return self.data


def c3_candidate_evidence(candidates, observer, healthy, mutant):
    event_ledgers = {
        label: {event["index"]: event for event in arm.get("events", [])}
        for label, arm in (("healthy", healthy), ("mutant", mutant))
    }
    projections = []
    for candidate in candidates:
        create = candidate["create_idx"]
        deleted = candidate["deleted_book"]
        first_creates = [
            index for index in observer.find("POST", "/books")
            if index < create and observer.write_param_key(index, "id", "BOOK") == deleted
        ]
        deletes = [
            index for index in observer.find("DELETE", "")
            if index < create and any(first < index for first in first_creates)
            and deleted in observer.path_keys(index)
        ]
        projection = {**candidate, "earlier_create_indices": first_creates, "delete_indices": deletes}
        for label, events in event_ledgers.items():
            creation = events.get(create)
            issued = ((creation or {}).get("captured_id_mapping") or {}).get(candidate["third_book"])
            projection[label] = {
                "earlier_creations": [events[index] for index in first_creates if index in events],
                "deletions": [events[index] for index in deletes if index in events],
                "later_creation": creation,
                "read_back": events.get(candidate["read_idx"]),
                "issued_id": issued,
                "prior_book_creations_with_same_id": [
                    index for index, event in events.items()
                    if index < create and issued is not None and any(
                        key.startswith("BOOK") and value == issued
                        for key, value in event.get("captured_id_mapping", {}).items()
                    )
                ],
            }
        projections.append(projection)
    return projections
