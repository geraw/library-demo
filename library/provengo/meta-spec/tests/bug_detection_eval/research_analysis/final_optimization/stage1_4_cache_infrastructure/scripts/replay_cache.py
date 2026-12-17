"""Stage 1.4: a safe, research-layer unified replay-cache interface.

This does NOT replace Phase 6's master_replay_cache.json (left untouched on disk, read-only
input) nor any later campaign's own result files (also untouched, read-only input). It builds a
NEW index on top of them, in this directory, that:

  1. Treats Phase 6's legacy cache entries as a SEPARATE, EXPLICITLY-FLAGGED-INCOMPATIBLE
     namespace: every one of its 92 entries covers only a 10-fault schema
     (B1,B2,C1,C3,F1,F2,F3,F4,F5,F6) with no `fault_inventory_version` tag, and 14 of the 92 are
     structurally broken (status_by_fault is JSON null). Neither of these is a reason to delete
     them -- they remain valid, complete evidence for the EARLIER, 10-fault questions they were
     originally used to answer -- but they must never be silently handed to a caller that expects
     the current 14-fault (v4_14fault_plus_b3) schema.
  2. Indexes the 84 already-correctly-tagged result files from the 4 later campaigns
     (overnight_research_campaign, corrected_ranking_state_optimization,
     final_state_feature_selection, stage1_state_feature_correctness) that all read pool_0..11
     from the SAME physical source (overnight_research_campaign/data/pools/pool_N.json --
     confirmed by direct grep of every one of their loading scripts), so a bare "pool_N" label is
     safe to treat as one canonical identity across all four.
  3. Exposes get()/put() with the 10 properties Stage 1.4's brief requires.

Canonical cache key: f"{pool_id}|{json.dumps(sorted(indices))}|{fault_inventory_version}"
  -- fault_inventory_version is part of the key itself, not a side-channel check, so two
  schema-incompatible evaluations of the identical ensemble can never collide or be confused.
"""
from __future__ import annotations

import json
import hashlib
import os
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
from replay_protocol import EVALUATOR_VERSION, SIX_STATUSES, valid_result

HERE = Path(__file__).resolve().parent
FO = HERE.parents[1]  # final_optimization
STAGE_DIR = HERE.parent
DATA_DIR = STAGE_DIR / "data"

LEGACY_CACHE_PATH = FO / "phase_6_final_state_validation" / "data" / "master_replay_cache.json"
LEGACY_VERSION = "phase6_legacy_10fault_untagged"  # synthetic version id; this schema never had one

# The 4 later campaigns whose result files are globbed for indexing.
LATER_CAMPAIGN_DIRS = [
    FO / "overnight_research_campaign" / "data",
    FO / "corrected_ranking_state_optimization" / "data",
    FO / "final_state_feature_selection" / "data",
    FO / "stage1_state_feature_correctness" / "data",
]

INDEX_PATH = DATA_DIR / "unified_cache_index.json"
PREFLIGHT_DIR = DATA_DIR / "preflight_records"
STATS_PATH = DATA_DIR / "cache_stats.json"
LOCK_DIR = DATA_DIR / ".locks"


def canonical_key(pool_id: str, indices: List[int], fault_inventory_version: str) -> str:
    """Canonical ensemble identity: pool + SORTED indices (order-independent) + schema version."""
    return f"{pool_id}|{json.dumps(sorted(int(i) for i in indices))}|{fault_inventory_version}"


def _is_complete_record(status_by_fault: Optional[Dict[str, str]]) -> bool:
    if status_by_fault is None:
        return False
    if not isinstance(status_by_fault, dict) or not status_by_fault:
        return False
    for v in status_by_fault.values():
        if v not in SIX_STATUSES:
            return False
    return True


class ReplayCache:
    """Historical index for inspection, plus a separate strict replay store."""

    def __init__(self):
        self.entries: Dict[str, Dict[str, Any]] = {}  # canonical_key -> record
        self.invalid: Dict[str, Dict[str, Any]] = {}  # canonical_key -> {"reason": ..., "source": ...}
        self.hits = 0
        self.misses = 0
        self._hit_miss_log: List[Dict[str, Any]] = []
        self._in_flight: set[str] = set()  # duplicate-request prevention within one process
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        LOCK_DIR.mkdir(parents=True, exist_ok=True)
        self._load_legacy_phase6()
        self._load_later_campaigns()
        self._load_overlay()

    # ---------------------------------------------------------------- indexing (read-only inputs)

    def _load_legacy_phase6(self):
        if not LEGACY_CACHE_PATH.exists():
            return
        raw = json.loads(LEGACY_CACHE_PATH.read_text(encoding="utf-8"))
        cache = raw.get("cache", {})
        prov = raw.get("provenance", {})
        for k, status_by_fault in cache.items():
            pool_id, idxs_str = k.split("|", 1)
            indices = json.loads(idxs_str)
            ck = canonical_key(pool_id, indices, LEGACY_VERSION)
            source = f"phase6_master_cache::{prov.get(k, 'unknown')}"
            if _is_complete_record(status_by_fault):
                self.entries[ck] = {
                    "pool_id": pool_id, "indices": sorted(indices),
                    "fault_inventory_version": LEGACY_VERSION,
                    "status_by_fault": status_by_fault, "source": source,
                    "compatible_with_current_pipeline": False,
                    "incompatibility_reason": "10-fault schema (B1,B2,C1,C3,F1-F6); missing B3,B4,B5,B6,C2; predates full-15-fault integration",
                }
            else:
                self.invalid[ck] = {"reason": "status_by_fault is null/incomplete in source file", "source": source,
                                     "pool_id": pool_id, "indices": sorted(indices)}

    def _load_later_campaigns(self):
        for base in LATER_CAMPAIGN_DIRS:
            if not base.exists():
                continue
            for fp in base.rglob("*.json"):
                try:
                    v = json.loads(fp.read_text(encoding="utf-8"))
                except (json.JSONDecodeError, UnicodeDecodeError, OSError):
                    continue
                if not isinstance(v, dict) or "status_by_fault" not in v or "indices" not in v:
                    continue
                pool_id = v.get("label") or ""
                # pool identity: prefer an explicit pool-like token; fall back to filename-derived pool_N
                indices = v.get("indices")
                fiv = v.get("fault_inventory_version")
                pool_token = self._infer_pool_token(fp, v)
                if pool_token is None or indices is None:
                    continue
                if fiv is None:
                    # Untagged result file with status_by_fault present: do NOT silently treat as
                    # current-schema-compatible. Record as invalid/untrusted rather than guessing.
                    ck_guess = canonical_key(pool_token, indices, "UNTAGGED")
                    self.invalid[ck_guess] = {"reason": "status_by_fault present but no fault_inventory_version tag",
                                               "source": str(fp.relative_to(FO)), "pool_id": pool_token, "indices": sorted(indices)}
                    continue
                ck = canonical_key(pool_token, indices, fiv)
                sbf = v.get("status_by_fault")
                source = str(fp.relative_to(FO))
                if _is_complete_record(sbf):
                    # First writer wins for a given canonical key (matches Phase 6's own `build_master_cache.py`
                    # convention of "if k in cache: return" -- do not overwrite an already-indexed entry).
                    if ck not in self.entries:
                        self.entries[ck] = {
                            "pool_id": pool_token, "indices": sorted(indices),
                            "fault_inventory_version": fiv, "status_by_fault": sbf, "source": source,
                            "compatible_with_current_pipeline": fiv == "v4_14fault_plus_b3",
                        }
                else:
                    self.invalid[ck] = {"reason": "status_by_fault is null/incomplete in source file", "source": source,
                                        "pool_id": pool_token, "indices": sorted(indices)}

    @staticmethod
    def _infer_pool_token(fp: Path, record: dict) -> Optional[str]:
        # Labels in these campaigns look like "pool0_ctdonly", "new_candidate_pool0", or the
        # filename itself encodes pool_N. Extract the first "pool<digits>" occurrence, normalized
        # to "pool_N" to match the canonical overnight_research_campaign/data/pools/pool_N.json
        # naming -- this is the SAME physical file for all 4 later campaigns (verified by grep of
        # every one of their loader scripts pointing at
        # overnight_research_campaign/data/pools/pool_{N}.json).
        import re
        for text in (record.get("label") or "", fp.name):
            m = re.search(r"pool_?(\d+)", text)
            if m:
                return f"pool_{m.group(1)}"
        return None

    def _load_overlay(self):
        if INDEX_PATH.exists():
            try:
                overlay = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
                for ck, rec in overlay.get("entries", {}).items():
                    self.entries.setdefault(ck, rec)
            except (json.JSONDecodeError, OSError):
                pass

    # ---------------------------------------------------------------------------- read path (get)

    @staticmethod
    def _record_path(key, pool_content_hash):
        filename = hashlib.sha256(f"{key}|{pool_content_hash}".encode()).hexdigest()
        return PREFLIGHT_DIR / f"{filename}.json"

    def get(self, pool_id: str, indices: List[int], fault_inventory_version: str,
            *, pool_content_hash: Optional[str] = None) -> Optional[Dict[str, Any]]:
        ck = canonical_key(pool_id, indices, fault_inventory_version)
        rec = None
        if fault_inventory_version == EVALUATOR_VERSION and pool_content_hash:
            try:
                rec = json.loads(self._record_path(ck, pool_content_hash).read_text(encoding="utf-8"))
            except (ValueError, OSError):
                pass
        if (valid_result(rec, indices, reusable=True)
                and rec.get("pool_id") == pool_id
                and rec.get("pool_content_hash") == pool_content_hash):
            self.hits += 1
            self._hit_miss_log.append({"key": ck, "result": "HIT", "source": rec.get("source"), "t": time.time()})
            return rec
        self.misses += 1
        self._hit_miss_log.append({"key": ck, "result": "MISS", "t": time.time()})
        return None

    # --------------------------------------------------------------------------- write path (put)

    def try_lock(self, pool_id: str, indices: List[int], fault_inventory_version: str) -> bool:
        """Duplicate-request prevention: an exclusive, atomic lock-file create.
        Returns True if the lock was acquired (caller should proceed and must call release()),
        False if another in-flight request already holds it (caller should wait/skip)."""
        ck = canonical_key(pool_id, indices, fault_inventory_version)
        if ck in self._in_flight:
            return False
        lock_path = LOCK_DIR / (ck.replace("|", "_").replace('"', "").replace(" ", "") + ".lock")
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(fd)
        except FileExistsError:
            return False
        self._in_flight.add(ck)
        return True

    def release(self, pool_id: str, indices: List[int], fault_inventory_version: str) -> None:
        ck = canonical_key(pool_id, indices, fault_inventory_version)
        self._in_flight.discard(ck)
        lock_path = LOCK_DIR / (ck.replace("|", "_").replace('"', "").replace(" ", "") + ".lock")
        try:
            lock_path.unlink()
        except FileNotFoundError:
            pass

    def put(self, pool_id: str, indices: List[int], fault_inventory_version: str,
            result: Dict[str, Any], source: str, pool_content_hash: Optional[str] = None) -> bool:
        """Store only reusable evidence. Keep records for different pool contents separate."""
        if (fault_inventory_version != EVALUATOR_VERSION or not pool_content_hash
                or not valid_result(result, indices, reusable=True)):
            return False
        ck = canonical_key(pool_id, indices, fault_inventory_version)
        rec = {
            "pool_id": pool_id, "indices": sorted(indices), "fault_inventory_version": fault_inventory_version,
            "status_by_fault": result["status_by_fault"], "source": source,
            "fault_evidence": result["fault_evidence"],
            "pool_content_hash": pool_content_hash,
        }
        if "evidence_schema_version" in result:
            rec["evidence_schema_version"] = result["evidence_schema_version"]
        PREFLIGHT_DIR.mkdir(parents=True, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(dir=PREFLIGHT_DIR, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(rec, f, indent=2)
            os.replace(tmp_path, self._record_path(ck, pool_content_hash))
        except Exception:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise
        return True

    # -------------------------------------------------------------------------------- statistics

    def stats(self) -> Dict[str, Any]:
        compatible = sum(1 for r in self.entries.values() if r.get("compatible_with_current_pipeline"))
        incompatible = len(self.entries) - compatible
        return {
            "total_valid_entries": len(self.entries),
            "compatible_with_current_14fault_pipeline": compatible,
            "incompatible_legacy_entries": incompatible,
            "invalid_entries_excluded": len(self.invalid),
            "hits_this_session": self.hits,
            "misses_this_session": self.misses,
            "hit_miss_log_length": len(self._hit_miss_log),
        }


if __name__ == "__main__":
    c = ReplayCache()
    print(json.dumps(c.stats(), indent=2))
