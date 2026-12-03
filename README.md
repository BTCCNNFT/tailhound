# TailHound 🐕

**An autonomous agent that hunts newly minted Solana tokens, scores them on live
CoinGecko on-chain data, and paper-trades the best on a public, verifiable track record.**

Built for the **Long Tail** hackathon (CoinGecko API × Superteam), AI agents track.
Data by CoinGecko API.

## What it does — research, monitor, decide, act

1. **Research.** Every cycle, TailHound polls CoinGecko's on-chain API for newly
   created Solana pools (`onchain/networks/solana/new_pools`) — the literal long tail:
   tokens minted minutes ago.
2. **Monitor.** Every pool it has ever seen goes on a persistent watchlist and is
   re-scored as it ages, so a pool spotted at 3 minutes old is judged again at 13, 23,
   33 minutes — not forgotten when it rotates off the new-pools list.
3. **Decide.** Transparent, deterministic scoring (0–100): liquidity, buy pressure,
   trader breadth, momentum, age — with hard gates (reserve floor, minimum traders,
   buy-ratio floor) before anything can be bought. No black box, no LLM vibes; every
   score shows its inputs.
4. **Act.** The agent opens and closes **paper positions** in a public portfolio
   marked to live CoinGecko prices (stop-loss, take-profit, max-hold and score-decay
   exits), and writes every decision to **Solana devnet** as a memo transaction — a
   tamper-evident public decision log anyone can verify on the explorer.

## Role of the CoinGecko API

CoinGecko is the agent's only data source: new-pool discovery, pool reserves,
transaction flow (buys/sells/unique traders), volume and price change all come from
the on-chain endpoints; open positions are marked to CoinGecko prices each cycle.
It runs keyless on the public API and uses a pro/Analyst key via
`COINGECKO_API_KEY` in `.env` when present (never committed).

## How it uses Solana

- The hunting ground is Solana: every pool scored is a Solana pool.
- Every decision is attested on Solana devnet (memo program) from the agent's own
  devnet wallet, with explorer links in `data/onchain-log.json` and the dashboard.
- Paper trading only — no real funds, no mainnet wallet, nothing to custody.

## Run it

```bash
cd agent
pip install -r requirements.txt
python3 run_scan.py          # one cycle: scan -> score -> decide -> log
python3 run_scan.py --loop   # repeat every 10 minutes
cd ../solana-logger
npm install
node log-decisions.js        # post pending decisions to Solana devnet
# dashboard: serve the repo root and open dashboard/index.html
python3 -m http.server 8000
```

## Layout

```
agent/          Python core: config, CoinGecko client, scorer, paper portfolio, scan loop
solana-logger/  Node: posts decisions as devnet memo transactions
dashboard/      static dashboard (reads data/state.json)
data/           decisions.jsonl (full audit log), state.json, portfolio, watchlist
RULES.md        hackathon rules as verified from official sources
DESIGN.md       concepts considered and why this one
```

## Live dashboard

https://tailhound.pages.dev/dashboard/ — portfolio, open positions, top
candidates with gate reasons, and the on-chain decision log. Data by CoinGecko API.

## Status (2026-12-03, virtual money)

- Paper portfolio started at $1,000 virtual; latest marked value
  $3,621.72 (PnL $+2,621.72), 50 closed
  trades, win rate 68.0%, 1 open position. One bad-tick exit
  (a $6.92 print vs a $0.00002 entry) was voided and refunded rather than
  booked; a >20x bad-tick guard now rejects such marks.
  This is a scorecard, not real money and not a profit promise; early results
  include both near-total losses on rug pulls and outsized paper gains, and
  the gates were tightened mid-run after the first losses (see `agent/config.py`).
- 49 decisions attested on Solana devnet as memo transactions from
  `8UL5Gc1TEEgRz45UJMSe8MEm3UumAfghbGCpy1KAm8kh`; full list in
  `data/onchain-log.json`. Latest: https://explorer.solana.com/tx/5vABs15f6QQQLfLhpVYTYHBfGcvGwz4ocSLDeF3Qm72PFYr9H2mMnsDFGJT2w1FY2x1mU5MKd9GGVXScfSJKBxSJ?cluster=devnet

## Honesty notes

- **Paper trading only.** The portfolio is a scorecard, not a fund. Nothing here is
  financial advice or a profit promise.
- New-token hunting is extremely high-risk; most newly minted tokens go to zero.
  The gates exist because the tail is mostly noise — the agent is picky by design.
- All thresholds live in `agent/config.py`; every cycle's inputs and decisions are
  in `data/decisions.jsonl`, so any result can be reproduced and audited.
