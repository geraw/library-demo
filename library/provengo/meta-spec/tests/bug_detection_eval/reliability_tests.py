"""Reliability tests for the sut_launcher.py pipe-drain fix (SUT_RELIABILITY_REPORT.md).
Run: python reliability_tests.py
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "mutation_pilot"))
sys.path.insert(0, str(HERE))
import replay_driver as rd  # noqa: E402
import sut_launcher as sl  # noqa: E402

POOL_PATH = HERE / "ranking_pilot" / "pools" / "pilot_size3_pool1.json"
RESULTS_PATH = HERE / "reliability_test_results.json"

results = {"tests": []}


def record(name, **fields):
    fields["name"] = name
    results["tests"].append(fields)
    print(f"[{name}] " + ", ".join(f"{k}={v}" for k, v in fields.items() if k != "name"))


def replay_n(starter, trace, n, label):
    with starter() as sut:
        rd.reset_sut(sut.base_url)
        rest = [e for e in trace if e.get("data", {}).get("lib") == "REST"][:n]
        t0 = time.time()
        per_request_latencies = []
        timed_out = False
        exc = None
        checks = []
        try:
            orig_http_request = rd.http_request

            def timed_request(method, url, body_obj=None, timeout=5.0):
                rt0 = time.time()
                res = orig_http_request(method, url, body_obj, timeout)
                per_request_latencies.append(round(time.time() - rt0, 4))
                return res

            rd.http_request = timed_request
            _, _, checks = rd.replay_full_trace(rest, sut.base_url)
        except rd.UnmappedIdError as e:
            exc = f"UnmappedIdError: {e}"
        except Exception as e:  # noqa: BLE001
            exc = f"{type(e).__name__}: {e}"
        finally:
            rd.http_request = orig_http_request
        elapsed = round(time.time() - t0, 2)
        mismatches = sum(1 for c in checks if c.match is False)
        nones = sum(1 for c in checks if c.match is None)
        record(
            label,
            pid=sut.pid, startup_s=round(sut.startup_seconds, 2),
            requested=n, completed=len(checks), elapsed_s=elapsed,
            mean_latency_s=round(sum(per_request_latencies) / len(per_request_latencies), 4) if per_request_latencies else None,
            max_latency_s=round(max(per_request_latencies), 4) if per_request_latencies else None,
            mismatches=mismatches, infra_none=nones, exception=exc,
            lines_drained=sut.lines_drained, process_alive_after=sut.process.poll() is None,
            exit_code=sut.process.returncode,
        )
        return len(checks) == n and exc is None and mismatches == 0


def main():
    pool = json.loads(POOL_PATH.read_text(encoding="utf-8"))
    trace0 = pool[0]
    trace1 = pool[1]

    print("=== Test 1: 30-event replay (literature_v003 baseline) ===")
    replay_n(lambda: sl.start_literature_v003("baseline"), trace0, 30, "30event_literature")

    print("=== Test 2: 50-event replay (literature_v003 baseline) ===")
    replay_n(lambda: sl.start_literature_v003("baseline"), trace0, 50, "50event_literature")

    print("=== Test 3: full 80-event replay, 3 independent repeats (literature_v003 baseline) ===")
    full_results = []
    for i in range(3):
        ok = replay_n(lambda: sl.start_literature_v003("baseline"), trace0, 80, f"80event_literature_rep{i+1}")
        full_results.append(ok)
    record("80event_literature_3x_all_passed", all_passed=all(full_results))

    print("=== Test 4: full 80-event replay against netbox_gitea (healthy) ===")
    replay_n(lambda: sl.start_netbox_gitea(None), trace0, 80, "80event_netbox_healthy")

    print("=== Test 5: full 80-event replay against netbox_gitea (F1 faulty) ===")
    replay_n(lambda: sl.start_netbox_gitea("F1"), trace0, 80, "80event_netbox_F1")

    print("=== Test 6: full 80-event replay against featurefuzz (healthy) ===")
    replay_n(lambda: sl.start_featurefuzz(None), trace0, 80, "80event_featurefuzz_healthy")

    print("=== Test 7: full 80-event replay against literature_v003 (B1 faulty) ===")
    replay_n(lambda: sl.start_literature_v003("B1"), trace0, 80, "80event_literature_B1")

    print("=== Test 8: different trace (trace1), full 80-event replay ===")
    replay_n(lambda: sl.start_literature_v003("baseline"), trace1, 80, "80event_literature_trace1")

    print("=== Test 9: state isolation -- two consecutive fresh instances must not share state ===")
    with sl.start_literature_v003("baseline") as sut_a:
        rd.reset_sut(sut_a.base_url)
        rd.http_request("POST", sut_a.base_url + "/users", {"name": "LeakProbe"})
        status_a, body_a = rd.http_request("GET", sut_a.base_url + "/users").status, rd.http_request("GET", sut_a.base_url + "/users").body
    with sl.start_literature_v003("baseline") as sut_b:
        rd.reset_sut(sut_b.base_url)
        status_b, body_b = rd.http_request("GET", sut_b.base_url + "/users").status, rd.http_request("GET", sut_b.base_url + "/users").body
    leaked = isinstance(body_b, list) and len(body_b) > 0
    record("state_isolation_two_fresh_instances", instance_a_pid=sut_a.pid, instance_b_pid=sut_b.pid,
           distinct_pids=sut_a.pid != sut_b.pid, instance_b_users_after_reset=body_b, leaked_state=leaked)

    RESULTS_PATH.write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    print(f"\nSaved full results to {RESULTS_PATH}")

    n_fail = sum(1 for t in results["tests"] if t.get("exception") or t.get("mismatches", 0) > 0)
    print(f"\n{len(results['tests'])} checks recorded, {n_fail} with exceptions/mismatches")


if __name__ == "__main__":
    main()
