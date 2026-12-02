"""Paper portfolio. Virtual money, real rules, everything logged.

Positions are marked to live CoinGecko prices each cycle. No real funds,
no wallet, no swaps — the portfolio is a scorecard for the agent's decisions,
labelled paper trading everywhere it appears.
"""
import json
import os
from datetime import datetime, timezone

import config


def _now_iso():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class Portfolio:
    def __init__(self, path=None):
        self.path = path or os.path.join(config.DATA_DIR, "portfolio.json")
        if os.path.exists(self.path):
            with open(self.path) as f:
                d = json.load(f)
            self.cash = d["cash"]
            self.positions = d["positions"]
            self.closed = d.get("closed", [])
        else:
            self.cash = config.STARTING_CAPITAL_USD
            self.positions = {}   # mint -> position dict
            self.closed = []

    def save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp_path = f"{self.path}.tmp.{os.getpid()}"
        with open(tmp_path, "w") as f:
            json.dump({"cash": round(self.cash, 2), "positions": self.positions,
                       "closed": self.closed}, f, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, self.path)

    def open_position(self, mint, name, pool_address, price_usd, score, size=None):
        if mint in self.positions:
            return None
        if len(self.positions) >= config.MAX_OPEN_POSITIONS:
            return None
        size = size or config.POSITION_SIZE_USD
        if self.cash < size:
            return None
        self.cash = round(self.cash - size, 2)
        pos = {
            "mint": mint, "name": name, "pool": pool_address,
            "entry_price": price_usd, "entry_score": score,
            "size_usd": size, "opened_at": _now_iso(),
            "last_price": price_usd, "last_score": score,
        }
        self.positions[mint] = pos
        return pos

    def close_position(self, mint, price_usd, reason):
        pos = self.positions.pop(mint, None)
        if not pos:
            return None
        proceeds = pos["size_usd"] * (price_usd / pos["entry_price"]) if pos["entry_price"] else 0.0
        pnl = round(proceeds - pos["size_usd"], 2)
        self.cash = round(self.cash + proceeds, 2)
        closed = dict(pos)
        closed.update({"exit_price": price_usd, "exit_reason": reason,
                       "closed_at": _now_iso(), "pnl_usd": pnl,
                       "pnl_pct": round(100 * pnl / pos["size_usd"], 2)})
        self.closed.append(closed)
        return closed

    def mark(self, mint, price_usd, score=None):
        pos = self.positions.get(mint)
        if not pos:
            return
        pos["last_price"] = price_usd
        if score is not None:
            pos["last_score"] = score

    def value(self):
        total = self.cash
        for pos in self.positions.values():
            total += pos["size_usd"] * (pos["last_price"] / pos["entry_price"]) if pos["entry_price"] else 0
        return round(total, 2)

    def summary(self):
        return {
            "cash_usd": round(self.cash, 2),
            "open_positions": len(self.positions),
            "closed_trades": len(self.closed),
            "total_value_usd": self.value(),
            "total_pnl_usd": round(self.value() - config.STARTING_CAPITAL_USD, 2),
            "win_rate": (round(100 * sum(1 for c in self.closed if c["pnl_usd"] > 0) / len(self.closed), 1)
                         if self.closed else None),
        }
