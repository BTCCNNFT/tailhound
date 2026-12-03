"""One TailHound scan cycle: research -> monitor -> decide -> act.

  python3 run_scan.py            # one cycle, writes data/state.json + log
  python3 run_scan.py --loop     # repeat every config.POLL_INTERVAL_MIN

Acting = paper-trading decisions in a public portfolio + a decision log
(data/decisions.jsonl). The Solana devnet memo logger consumes the same log
entries (see solana-logger/).
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(__file__))
import config
from coingecko import CoinGecko
from portfolio import Portfolio
from scorer import base_mint, score_pool


def now_iso():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def log_decision(entry):
    os.makedirs(config.DATA_DIR, exist_ok=True)
    with open(config.DECISIONS_LOG, "a") as f:
        f.write(json.dumps(entry) + "\n")
        f.flush()
        os.fsync(f.fileno())


def atomic_write_json(path, payload):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp_path = f"{path}.tmp.{os.getpid()}"
    with open(tmp_path, "w") as f:
        json.dump(payload, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp_path, path)


def load_watchlist():
    if os.path.exists(config.WATCHLIST_FILE):
        with open(config.WATCHLIST_FILE) as f:
            return json.load(f)
    return {}


def save_watchlist(wl):
    atomic_write_json(config.WATCHLIST_FILE, wl)


def run_cycle(cg, pf):
    started = now_iso()
    pools = []
    # Keyless tier only serves page 1 of new_pools (page 2+ returns 401,
    # observed 2026-12-02); with an API key, paginate as configured.
    pages = config.NEW_POOLS_PAGES if config.COINGECKO_API_KEY else 1
    for page in range(1, pages + 1):
        try:
            pools += cg.new_pools(page=page).get("data", [])
        except Exception as e:
            if page == 1:
                raise
            # A later page failing (e.g. keyless 401) ends pagination;
            # keep what was already fetched instead of killing the cycle.
            print(f"  note: new_pools page {page} unavailable ({e}); "
                  f"continuing with {len(pools)} pools")
            break
        time.sleep(1.5)  # stay polite on the keyless rate limit

    # --- Monitor: remember every pool; re-check the best ones that rotated
    # off the new-pools list, so a pool spotted at 3 minutes old is re-scored
    # as it ages instead of being forgotten. ---
    wl = load_watchlist()
    fresh_addresses = set()
    for pool in pools:
        a = pool["attributes"]
        fresh_addresses.add(a["address"])
        score, _, _, _, inputs = score_pool(pool)
        prev = wl.get(a["address"], {})
        wl[a["address"]] = {
            "name": a.get("name"), "mint": base_mint(pool),
            "first_seen": prev.get("first_seen", started),
            "last_seen": started, "last_score": score, "last_inputs": inputs,
        }
    stale = [(addr, w) for addr, w in wl.items() if addr not in fresh_addresses]
    stale.sort(key=lambda kv: kv[1]["last_score"], reverse=True)
    refetch = [addr for addr, _ in stale[:config.WATCHLIST_REFETCH_TOP]]
    if refetch:
        try:
            for d in cg.pools_multi(config.NETWORK, refetch).get("data", []):
                pools.append(d)
                addr = d["attributes"]["address"]
                score, _, _, _, inputs = score_pool(d)
                if addr in wl:
                    wl[addr].update({"last_seen": started, "last_score": score,
                                     "last_inputs": inputs})
        except Exception as e:
            # Keyless tier restricts per-pool endpoints (401) and rate-limits
            # hard (429). Degrade: fresh new_pools data still drives the cycle;
            # with the free Analyst key this path works fully.
            print(f"  note: watchlist re-fetch unavailable this cycle ({e})")
    # Prune pools older than the tail window.
    cutoff = datetime.now(timezone.utc).timestamp() - config.MAX_POOL_AGE_HOURS * 3600
    wl = {addr: w for addr, w in wl.items()
          if datetime.fromisoformat(w["first_seen"].replace("Z", "+00:00")).timestamp() > cutoff}
    save_watchlist(wl)

    scored = []
    for pool in pools:
        score, breakdown, passed, reasons, inputs = score_pool(pool)
        a = pool["attributes"]
        scored.append({
            "pool": a["address"], "name": a.get("name"),
            "mint": base_mint(pool),
            "price_usd": float(a.get("base_token_price_usd") or 0),
            "score": score, "breakdown": breakdown,
            "gate_pass": passed, "gate_reasons": reasons, "inputs": inputs,
        })
    scored.sort(key=lambda s: s["score"], reverse=True)
    # Fresh pages and watchlist re-fetches can repeat pools/mints. Keep the
    # highest-scored pool per mint so counts and candidates are not inflated.
    deduped = []
    seen_mints = set()
    for s in scored:
        if s["mint"] in seen_mints:
            continue
        seen_mints.add(s["mint"])
        deduped.append(s)
    scored = deduped
    by_mint = {s["mint"]: s for s in scored}

    actions = []

    # --- Monitor + exit checks on open positions ---
    # Batch re-fetch positions whose pools rotated off the fresh list.
    missing = [pos for mint, pos in pf.positions.items() if mint not in by_mint]
    marks_stale = False
    if missing:
        try:
            for d in cg.pools_multi(config.NETWORK, [p["pool"] for p in missing]).get("data", []):
                mint = base_mint(d)
                price = float(d["attributes"].get("base_token_price_usd") or 0)
                score, _, _, _, _ = score_pool(d)
                pos = pf.positions.get(mint)
                # Bad-tick guard: a >20x jump vs entry in one mark is treated
                # as a data glitch (observed 2026-12-03: $6.92 vs $0.00002),
                # not a real exit price. Keep the last sane mark.
                if pos and pos["entry_price"] and price / pos["entry_price"] > 20:
                    print(f"  note: rejecting bad tick for {pos['name']}: {price}")
                    continue
                pf.mark(mint, price, score)
        except Exception as e:
            marks_stale = True
            print(f"  note: position re-mark unavailable this cycle ({e}); keeping last marks")
    for mint in list(pf.positions.keys()):
        pos = pf.positions[mint]
        s = by_mint.get(mint)
        if s and not (pos["entry_price"] and s["price_usd"] / pos["entry_price"] > 20):
            pf.mark(mint, s["price_usd"], s["score"])
        pos = pf.positions[mint]
        pnl_pct = 100 * (pos["last_price"] / pos["entry_price"] - 1) if pos["entry_price"] else 0
        held_h = (datetime.now(timezone.utc)
                  - datetime.fromisoformat(pos["opened_at"].replace("Z", "+00:00"))
                  ).total_seconds() / 3600
        reason = None
        if pnl_pct <= config.STOP_LOSS_PCT:
            reason = f"stop-loss {pnl_pct:.1f}%"
        elif pnl_pct >= config.TAKE_PROFIT_PCT:
            reason = f"take-profit {pnl_pct:.1f}%"
        elif held_h >= config.MAX_HOLD_HOURS:
            reason = f"max-hold {held_h:.1f}h"
        elif pos.get("last_score", 100) < config.SCORE_EXIT_BELOW:
            reason = f"score decay to {pos['last_score']}"
        if reason:
            closed = pf.close_position(mint, pos["last_price"], reason)
            actions.append({"action": "CLOSE", **closed})
            print(f"  CLOSE {closed['name']} {reason} pnl ${closed['pnl_usd']:+.2f}")

    # --- Decide + act: open top candidates that pass the gates ---
    opened = 0
    for s in scored:
        if opened >= config.MAX_NEW_POSITIONS_PER_CYCLE:
            break
        if not s["gate_pass"] or s["score"] < config.OPEN_THRESHOLD:
            continue
        pos = pf.open_position(s["mint"], s["name"], s["pool"], s["price_usd"], s["score"])
        if pos:
            opened += 1
            actions.append({"action": "OPEN", **pos})
            print(f"  OPEN {s['name']} score {s['score']} @ ${s['price_usd']:.8g}")

    pf.save()

    entry = {
        "cycle_at": started,
        "pools_scanned": len(scored),
        "gate_passed": sum(1 for s in scored if s["gate_pass"]),
        "top_candidates": [{k: s[k] for k in ("name", "pool", "mint", "score",
                                              "gate_pass", "gate_reasons", "inputs")}
                           for s in scored[:10]],
        "actions": actions,
        "portfolio": pf.summary(),
        "watchlist_size": len(wl),
    }
    log_decision(entry)

    state = {
        "updated_at": now_iso(),
        "attribution": "Data by CoinGecko API",
        "portfolio": pf.summary(),
        "open_positions": list(pf.positions.values()),
        "closed_positions": pf.closed[-20:],
        "top_candidates": entry["top_candidates"],
        "pools_scanned": entry["pools_scanned"],
        "gate_passed": entry["gate_passed"],
        "watchlist_size": entry["watchlist_size"],
        "marks_stale": marks_stale,
    }
    atomic_write_json(config.STATE_FILE, state)

    print(f"[{started}] scanned {entry['pools_scanned']} pools, "
          f"{entry['gate_passed']} passed gates, {len(actions)} actions, "
          f"portfolio ${pf.value():,.2f}")
    return entry


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--loop", action="store_true", help="run forever on the poll interval")
    args = ap.parse_args()
    cg = CoinGecko()
    print("ping:", cg.ping())
    pf = Portfolio()
    while True:
        run_cycle(cg, pf)
        if not args.loop:
            break
        time.sleep(config.POLL_INTERVAL_MIN * 60)


if __name__ == "__main__":
    main()
