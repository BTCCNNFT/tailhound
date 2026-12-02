"""TailHound — config. All thresholds in one place, all decisions reproducible."""
import os

# --- CoinGecko public API (keyless). A pro key can be dropped in via env. ---
COINGECKO_BASE = os.environ.get("COINGECKO_BASE", "https://api.coingecko.com/api/v3")
COINGECKO_API_KEY = os.environ.get("COINGECKO_API_KEY", "")  # never commit; .env only
# Public (keyless) rate limit is low: be polite.
REQUEST_TIMEOUT = 30
RETRY_BACKOFF_S = [5, 15, 30]

# --- Scanner ---
NETWORK = "solana"
NEW_POOLS_PAGES = 2          # pages of new_pools per cycle (keyless tier: page 1 only, page 2+ 401s)
MIN_POOL_AGE_MIN = 10        # ignore pools younger than this (unproven / rug-prone)
MAX_POOL_AGE_HOURS = 48      # ignore pools older than this (no longer "new tail")
POLL_INTERVAL_MIN = 10       # intended cadence between cycles

# --- Scoring (0-100). Deterministic, inputs shown on the dashboard. ---
# Liquidity floor: pools below this reserve are untradeable noise.
MIN_RESERVE_USD = 25_000
# Buy-pressure: buys / (buys + sells) over the trailing hour window.
# Both bounds matter: too low is weak demand; near-100% buys with no sells is
# a wash/rug signature, not organic demand.
MIN_BUY_RATIO_H1 = 0.55
MAX_BUY_RATIO_H1 = 0.90
MIN_TRADERS_H1 = 25           # unique traders in last hour
MIN_TX_H1 = 50                # total tx in last hour
MAX_PRICE_CHANGE_H1_PCT = 150.0  # do not chase already-vertical pools
# Weights sum to 100.
W_LIQUIDITY = 25
W_BUY_PRESSURE = 30
W_TRADER_BREADTH = 20
W_MOMENTUM_H1 = 15
W_AGE = 10
# A pool must score >= this to open a paper position.
OPEN_THRESHOLD = 70
MAX_NEW_POSITIONS_PER_CYCLE = 1  # avoid buying a correlated basket at once
# Exit rules.
STOP_LOSS_PCT = -20.0         # vs entry price
TAKE_PROFIT_PCT = 75.0
MAX_HOLD_HOURS = 24           # positions older than this are closed
SCORE_EXIT_BELOW = 40         # close when re-score falls below this

# --- Paper portfolio ---
STARTING_CAPITAL_USD = 1_000.0
POSITION_SIZE_USD = 50.0
MAX_OPEN_POSITIONS = 3

# --- Paths ---
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
DECISIONS_LOG = os.path.join(DATA_DIR, "decisions.jsonl")
STATE_FILE = os.path.join(DATA_DIR, "state.json")

# --- Watchlist (monitor verb: pools are remembered and re-scored as they age) ---
WATCHLIST_FILE = os.path.join(DATA_DIR, "watchlist.json")
WATCHLIST_REFETCH_TOP = 30   # max watchlist pools re-fetched per cycle (one batch call)
