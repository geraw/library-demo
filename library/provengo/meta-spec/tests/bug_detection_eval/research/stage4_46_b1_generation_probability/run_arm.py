"""Stage 4.46 generation driver. Generates `size` traces at `max_length` by chunking into
10-trace provengo.bat invocations (the same per-batch unit this research track's historical
pipeline already uses), immediately stripping each raw batch to lean form (population.py's own
lean_trace, which just drops the bulky Java-serialization `callback` field) and deleting the raw
file before the next chunk - raw batches at length=80 run ~360MB each, so without this,
size=300 would risk the disk floor; with it, peak transient usage stays near one chunk's size.
"""
import ctypes
import hashlib
import json
import orjson
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
POP_SCRIPTS = HERE.parents[1] / "research_analysis/final_optimization/stage1_6_13/scripts"
sys.path.insert(0, str(POP_SCRIPTS))
import population as p  # noqa: E402

PROVENGO = r"C:\Program Files\Provengo\Provengo Cli\provengo.bat"
PROJECT = HERE.parents[4]  # library/provengo
CHUNK = 10
MIN_FREE_GB = 5.0


def free_gb():
    free = ctypes.c_ulonglong(0)
    ctypes.windll.kernel32.GetDiskFreeSpaceExW(ctypes.c_wchar_p("C:\\"), None, None, ctypes.pointer(free))
    return free.value / (1024 ** 3)


def run_chunk(size, max_length, raw_path, log_path):
    cmd = [PROVENGO, "--batch-mode", "sample", "--overwrite", "--size", str(size),
           "--max-length", str(max_length), "-o", str(raw_path), "."]
    t0 = time.time()
    with open(log_path, "w", encoding="utf-8") as logf:
        result = subprocess.run(cmd, cwd=str(PROJECT), stdout=logf, stderr=subprocess.STDOUT)
    elapsed = time.time() - t0
    return cmd, result.returncode, elapsed


def generate_population(total_size, max_length, out_dir, label):
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    lean_traces = []
    chunk_records = []
    produced = 0
    chunk_idx = 0
    while produced < total_size:
        if free_gb() < MIN_FREE_GB:
            return {"status": "ABORTED_DISK_FLOOR", "free_gb": free_gb(),
                    "produced_before_abort": produced, "chunk_records": chunk_records,
                    "lean_traces": lean_traces}
        this_size = min(CHUNK, total_size - produced)
        raw_path = out_dir / f"{label}_chunk{chunk_idx}_raw.json"
        log_path = out_dir / f"{label}_chunk{chunk_idx}.log"
        cmd, rc, elapsed = run_chunk(this_size, max_length, raw_path, log_path)
        rec = {"chunk": chunk_idx, "size": this_size, "cmd": cmd, "returncode": rc,
               "elapsed_s": round(elapsed, 2), "free_gb_after": round(free_gb(), 2)}
        if rc != 0 or not raw_path.exists():
            rec["error"] = "generation_failed"
            chunk_records.append(rec)
            return {"status": "GENERATION_FAILED", "chunk_records": chunk_records,
                    "lean_traces": lean_traces}
        rec["raw_sha256"] = hashlib.sha256(raw_path.read_bytes()).hexdigest()
        rec["raw_bytes"] = raw_path.stat().st_size
        chunk_traces = []
        for _loc, tr in p.traces_in(p.load_trace_file(raw_path)):
            chunk_traces.append(p.lean_trace(tr))
        rec["traces_found"] = len(chunk_traces)
        lean_traces.extend(chunk_traces)
        raw_path.unlink()  # discard bloated raw file immediately
        chunk_records.append(rec)
        produced += len(chunk_traces)
        chunk_idx += 1
    lean_path = out_dir / f"{label}_lean.json"
    with lean_path.open("wb") as f:
        f.write(orjson.dumps(lean_traces, option=orjson.OPT_INDENT_2))
    return {"status": "OK", "chunk_records": chunk_records, "lean_path": str(lean_path),
            "total_traces": len(lean_traces),
            "lean_sha256": hashlib.sha256(lean_path.read_bytes()).hexdigest()}


if __name__ == "__main__":
    size, max_length, out_dir, label = sys.argv[1:5]
    free_before = free_gb()
    t0 = time.time()
    result = generate_population(int(size), int(max_length), out_dir, label)
    result["free_gb_before"] = round(free_before, 2)
    result["free_gb_after"] = round(free_gb(), 2)
    result["total_elapsed_s"] = round(time.time() - t0, 2)
    print(json.dumps({k: v for k, v in result.items() if k != "lean_traces"}, indent=2))
