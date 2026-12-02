"""Deterministic scoring for newly listed Solana pools.

Every input comes from CoinGecko on-chain data (see coingecko.py). Nothing is
hidden: score_pool() returns the total plus the per-factor breakdown, and the
dashboard shows the inputs next to the score.
"""
import math
from datetime import datetime, timezone

import config


def _f(x, default=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def pool_age_minutes(pool, now=None):
    created = pool["attributes"].get("pool_created_at")
    if not created:
        return None
    t = datetime.fromisoformat(created.replace("Z", "+00:00"))
    now = now or datetime.now(timezone.utc)
    return max(0.0, (now - t).total_seconds() / 60.0)


def _log_scale(x, lo, hi):
    """0 at <=lo, 1 at >=hi, log-interpolated between."""
    if x <= lo:
        return 0.0
    if x >= hi:
        return 1.0
    return math.log(x / lo) / math.log(hi / lo)


def score_pool(pool):
    """Return (score 0-100, breakdown dict, gate_pass bool, gate_reasons list)."""
    a = pool["attributes"]
    tx = a.get("transactions", {}).get("h1", {})
    buys = tx.get("buys", 0) or 0
    sells = tx.get("sells", 0) or 0
    traders = tx.get("unique_traders", 0) or 0
    total_tx = buys + sells
    buy_ratio = (buys / total_tx) if total_tx else 0.0
    reserve = _f(a.get("reserve_in_usd"))
    h1_chg = _f(a.get("price_change_percentage", {}).get("h1"))
    vol_h1 = _f(a.get("volume_usd", {}).get("h1"))
    age_min = pool_age_minutes(pool)

    reasons = []
    if reserve < config.MIN_RESERVE_USD:
        reasons.append(f"reserve ${reserve:,.0f} < ${config.MIN_RESERVE_USD:,}")
    if total_tx < config.MIN_TX_H1:
        reasons.append(f"h1 tx {total_tx} < {config.MIN_TX_H1}")
    if traders < config.MIN_TRADERS_H1:
        reasons.append(f"h1 traders {traders} < {config.MIN_TRADERS_H1}")
    if buy_ratio < config.MIN_BUY_RATIO_H1:
        reasons.append(f"h1 buy ratio {buy_ratio:.2f} < {config.MIN_BUY_RATIO_H1}")
    if sells == 0 or buy_ratio > config.MAX_BUY_RATIO_H1:
        reasons.append(f"h1 buy ratio {buy_ratio:.2f} > {config.MAX_BUY_RATIO_H1} or no sells")
    if h1_chg > config.MAX_PRICE_CHANGE_H1_PCT:
        reasons.append(f"h1 price change {h1_chg:.1f}% > {config.MAX_PRICE_CHANGE_H1_PCT:.0f}%")
    if age_min is None or age_min < config.MIN_POOL_AGE_MIN:
        reasons.append(f"age {age_min} min < {config.MIN_POOL_AGE_MIN} min")
    if age_min is not None and age_min > config.MAX_POOL_AGE_HOURS * 60:
        reasons.append(f"age {age_min / 60:.1f}h > {config.MAX_POOL_AGE_HOURS}h")

    breakdown = {
        "liquidity": round(config.W_LIQUIDITY * _log_scale(reserve, 1_000, 50_000), 1),
        "buy_pressure": round(config.W_BUY_PRESSURE * max(0.0, (buy_ratio - 0.5) / 0.5), 1),
        "trader_breadth": round(config.W_TRADER_BREADTH * _log_scale(max(traders, 1), 5, 50), 1),
        "momentum_h1": round(config.W_MOMENTUM_H1 * max(0.0, min(h1_chg, 100.0) / 100.0), 1),
        "age": 0.0,
    }
    if age_min is not None:
        # Sweet spot 15 min – 6 h; very new is unproven, old is no longer tail.
        if age_min < 15:
            age_score = age_min / 15.0
        elif age_min <= 360:
            age_score = 1.0
        else:
            age_score = max(0.0, 1.0 - (age_min - 360) / (24 * 60 - 360))
        breakdown["age"] = round(config.W_AGE * age_score, 1)

    score = round(sum(breakdown.values()), 1)
    inputs = {
        "reserve_usd": round(reserve, 2),
        "volume_h1_usd": round(vol_h1, 2),
        "buys_h1": buys,
        "sells_h1": sells,
        "buy_ratio_h1": round(buy_ratio, 3),
        "traders_h1": traders,
        "tx_h1": total_tx,
        "price_change_h1_pct": round(h1_chg, 2),
        "age_min": round(age_min, 1) if age_min is not None else None,
    }
    return score, breakdown, not reasons, reasons, inputs


def base_mint(pool):
    """Solana mint address of the base token, from relationships."""
    rel = pool.get("relationships", {}).get("base_token", {}).get("data", {})
    token_id = rel.get("id", "")
    return token_id.replace("solana_", "")
