#!/usr/bin/env python3
"""Run one scheduled TailHound cycle safely.

The wrapper is deliberately boring: it takes an exclusive file lock, refuses
near-duplicate retries, stops at the hackathon submission deadline, and then
calls the same one-cycle code path as ``run_scan.py``.  It never prints the
optional CoinGecko key loaded from the project ``.env`` file.
"""

import fcntl
import json
import os
import sys
from datetime import datetime, timezone


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT_DIR = os.path.join(ROOT, "agent")
DATA_DIR = os.path.join(ROOT, "data")
DECISIONS_LOG = os.path.join(DATA_DIR, "decisions.jsonl")
LOCK_FILE = os.path.join(DATA_DIR, ".tailhound.lock")

# 2026-12-15 23:59 UTC == 2026-12-16 07:59 CST.
DEADLINE = datetime(2026, 12, 15, 23, 59, tzinfo=timezone.utc)
MIN_CYCLE_GAP_SECONDS = 8 * 60


def load_project_env():
    """Load only the two supported CoinGecko settings from .env, if present.

    This intentionally does not source the file as shell code.  Existing
    process environment values win, and values are never printed.
    """
    path = os.path.join(ROOT, ".env")
    if not os.path.exists(path):
        return
    allowed = {"COINGECKO_API_KEY", "COINGECKO_BASE"}
    with open(path, encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            if key not in allowed or key in os.environ:
                continue
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            os.environ[key] = value


def last_cycle_at():
    """Return the timestamp of the newest valid decision row, if any."""
    if not os.path.exists(DECISIONS_LOG):
        return None
    # A cycle row is only a few KB; reading the tail keeps this O(1)-ish even
    # after thousands of scheduled cycles.
    with open(DECISIONS_LOG, "rb") as f:
        f.seek(0, os.SEEK_END)
        size = f.tell()
        f.seek(max(0, size - 262_144))
        tail = f.read().decode("utf-8", errors="ignore")
    for line in reversed(tail.splitlines()):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            return datetime.fromisoformat(row["cycle_at"].replace("Z", "+00:00"))
        except (KeyError, TypeError, ValueError, json.JSONDecodeError):
            continue
    return None


def main():
    now = datetime.now(timezone.utc)
    if now >= DEADLINE:
        print("TAILHOUND_DEADLINE_PASSED: submission deadline reached; no cycle run")
        return 0

    os.makedirs(DATA_DIR, exist_ok=True)
    lock_handle = open(LOCK_FILE, "a+", encoding="utf-8")
    try:
        try:
            fcntl.flock(lock_handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("TAILHOUND_SKIPPED_LOCKED: another cycle is already running")
            return 0

        # Re-check after taking the lock: another process may have completed
        # a cycle while this invocation was starting.
        now = datetime.now(timezone.utc)
        if now >= DEADLINE:
            print("TAILHOUND_DEADLINE_PASSED: submission deadline reached; no cycle run")
            return 0
        previous = last_cycle_at()
        if previous is not None:
            gap = (now - previous).total_seconds()
            if gap < MIN_CYCLE_GAP_SECONDS:
                print(
                    "TAILHOUND_SKIPPED_DUPLICATE: "
                    f"last cycle was {gap:.0f}s ago (< {MIN_CYCLE_GAP_SECONDS}s)"
                )
                return 0

        load_project_env()
        sys.path.insert(0, AGENT_DIR)
        import run_scan
        from coingecko import CoinGecko
        from portfolio import Portfolio

        cg = CoinGecko()
        print("ping:", cg.ping())
        entry = run_scan.run_cycle(cg, Portfolio())
        print(
            "TAILHOUND_CYCLE_OK "
            f"cycle_at={entry['cycle_at']} pools_scanned={entry['pools_scanned']} "
            f"actions={len(entry['actions'])} watchlist_size={entry['watchlist_size']}"
        )
        return 0
    finally:
        lock_handle.close()


if __name__ == "__main__":
    raise SystemExit(main())
