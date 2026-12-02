# Design — AI agents track

## The track, in one line
Agents that **research, monitor, decide and act** on live CoinGecko data — on Solana.

## Concepts considered

### A. TailHound — autonomous Solana long-tail scout ✅ CHOSEN
An agent that hunts **newly minted Solana tokens** (the literal long tail), scores them
on live CoinGecko on-chain data, and paper-trades the best on a public, verifiable
track record.
- **Research:** polls CoinGecko `onchain/networks/solana/new_pools` + trending; enriches
  each pool with price, liquidity, volume, tx flow (buys vs sells, unique traders).
- **Monitor:** re-polls on a fixed cadence; every pool is re-scored as it ages.
- **Decide:** transparent deterministic scoring (no black box, no profit promises):
  liquidity floor, buy-pressure ratio, trader breadth, momentum, age window.
- **Act:** (1) opens/closes paper positions in a public portfolio marked to live
  CoinGecko prices; (2) writes every decision as a memo transaction on Solana
  **devnet** — a tamper-evident public decision log with explorer links; (3) publishes
  ranked hunt reports to a static dashboard.
- **Why it wins:** it *is* the hackathon theme (new Solana tokens = the long tail);
  it does all four track verbs visibly; it is differentiated from dashboards and from
  the kit's own recipes (tokenized-stock screener, issuer comparison — a different
  corner); its track record is checkable by judges (devnet txs + mark-to-market PnL).
- **Feasibility:** all data free and keyless today (public CoinGecko API verified live
  2026-12-02: `new_pools` returns real pools with creation time, prices, tx counts);
  devnet SOL is free from faucet; dashboard is static HTML. No paid key, no real
  wallet funding, no LLM key needed — scoring is deterministic rules, which is also
  more credible than an LLM "vibe" agent.

### B. StockSol — tokenized-stock depeg rotation agent ❌ REJECTED
Monitor tokenized stocks (xStocks etc.) on Solana vs their underlying via CoinGecko,
flag depegs, paper-trade the spread on devnet.
- Rejected: the kit's own recipes already cover this corner (a tokenized-stock
  screener and an issuer-comparison tool, per coverage of the kit). Building near the
  recipes risks the "recipe with a new skin" disqualification. Differentiation is weak.

### C. TailBrief — AI morning-brief writer ❌ REJECTED
Watch trending Solana coins, write plain-language morning briefs (what moved, why,
on-chain evidence), publish to a web feed.
- Rejected: "act" is weak (just publishing); a formatting agent is thin and many
  entries will look like it; and real LLM generation needs an API key we do not have.
  Deterministic briefs from numbers alone are not a compelling agent.

## Product shape
- **Agent (Python, stdlib + requests):** poll → enrich → score → decide → log.
  Runs on a schedule; every cycle appends to `data/decisions.jsonl` and rewrites
  `data/state.json` (the dashboard's data source).
- **Solana logger (Node + @solana/web3.js, devnet):** each decision → one memo tx
  from the agent's devnet wallet (faucet-funded, no real funds). Explorer links in
  the dashboard and in `decisions.jsonl`.
- **Dashboard (static HTML, no build step):** leaderboard of scored pools, open paper
  positions with live mark-to-market, decision log with devnet links, "Data by
  CoinGecko API" attribution on every data surface.
- **Paper portfolio:** starts at $1,000 virtual; max 3 open positions; fixed
  position size $50; at most 1 new position per cycle; exit on score decay / age /
  stop-loss rules. Entry gates require reserve ≥ $25,000, pool age ≥ 10 minutes,
  ≥ 25 traders and ≥ 50 transactions in the last hour, sells present, buy ratio
  ≤ 90%, 1h price change ≤ 150%, and score ≥ 70. All rules in
  `agent/config.py`, all decisions reproducible from the log. The track record is
  continuous: early losses under the looser first rules remain in the same public
  record as later results under the tightened rules.

## Honesty rules (built into the product, not just the pitch)
- Paper trading is labelled paper trading everywhere. No profit promises.
- Every score shows its inputs; no hidden signals.
- New-token hunting is high-risk by nature; the dashboard says so.
- No API keys in the repo, ever (`.env` + `env.example` only).
