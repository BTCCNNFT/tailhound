# Long Tail — verified rules (checked 2026-12-02, all against official sources)

## Official sources
- Listing: https://superteam.fun/earn/hackathon/long-tail (Superteam Earn, `__NEXT_DATA__` payload read directly)
- Builder Kit: https://gcko.io/ao8aje5 (CoinGecko)
- CoinGecko API docs: https://docs.coingecko.com (Agent SKILL + MCP server)

## The facts (no contradictions with the brief)
- **Name:** Long Tail: a CoinGecko API Hackathon on Solana. Tagline: "From Bitcoin to tokenized stocks: build on Solana with data that covers the long tail."
- **Organisers:** CoinGecko API (sponsor, Gecko Labs Pte. Ltd., Singapore; funding source USDC) + Superteam (Superteam USA lead).
- **Build window:** 2026-12-01 00:00 UTC → **2026-12-15 23:59:59 UTC** (= **2026-12-16 07:59 CST**).
- **Results:** 2026-12-22 12:00 UTC.
- **Prize:** $25,000 in USDC + one-year CoinGecko API plans valued at $84,240, across **4 tracks, 20 winners (5 per track)**. Page headline says "$100,000+" (cash + stated plan value). Per-track value quoted by secondary coverage: $27,310 in USDC + API plans; **the exact per-place USDC split is NOT published on the listing** — do not quote a per-place figure.
- **Tracks:** (1) Analytics, data and media; (2) **AI agents — agents that research, monitor, decide and act on live CoinGecko data**; (3) Consumer apps; (4) Trading and financial markets.
- **Submission (all required unless noted), via Superteam Earn:**
  1. Public GitHub repository (link)
  2. Demo video, up to 3 minutes (YouTube, Loom or X), viewable by anyone with the link
  3. Project name and one-line pitch
  4. What role does CoinGecko API play in your project?
  5. How does your project use Solana?
  6. Team members' X handles
  7. Any feedback on building with CoinGecko API? (optional)
- **Entry must be a working product that uses Solana.** Hackathon submissions are free (no Superteam credits needed).
- **Builder Kit rules:**
  - Free Analyst plan access (normally $129/mo) for registered builders until 31 Dec — claim via the access form, which asks for your Superteam Earn profile.
  - Four reference "recipes", one per track. **A recipe with a new skin will NOT be considered for prizes** — build your own idea.
  - **Never commit API keys** (`.env` + `env.example`). A leaked key disqualifies the entry.
  - **Attribution:** show "Data by CoinGecko API" wherever the data appears.
  - AI setup: CoinGecko MCP server + Docs MCP + Agent Skill, plus Solana MCP server and developer skill.
  - Help: builders Telegram group; AI assistant in the CoinGecko API docs.

## Gaps / NOT verified from official sources — do not assert these
- **China eligibility:** the listing FAQ ("Who can take part?") is JS-loaded; a fresh official-page text fetch on 2026-12-02 exposed only the "FAQs" heading, not the answers. The official Superteam Earn Terms of Use (effective 2026-11-30, https://superteam.fun/earn/terms-of-use.pdf) require users to have reached the age of majority or 18, not be subject to specified sanctions lists, and not be located in or a citizen/resident of a jurisdiction where use of the Services would be illegal. The terms do **not** name China, and they do not confirm event-specific eligibility or prize payment to a China resident. **China eligibility therefore remains NOT confirmed from an official event source.** Verify the FAQ / ask in the builders Telegram before submitting.
- **Judging criteria:** no explicit rubric is published on the listing. (For reference, the sibling Solana Foundation perps hackathon judges on "could this be a real product that people will actually use?" — do not assume the same rubric here.)
- **Per-place prize split:** not published (see above).
- **Multiple-track entries / prior work:** FAQ covers these, answers not extracted — check before submitting.
- **AI-agents recipe name:** the kit's recipe list could not be fully extracted (one preview seen: "consumer-wallet"). Not needed for our build.

## FAQ verbatim (read via live browser 2026-12-02 13:28 CST)

- "Who can take part?" — "Anyone, as an individual or a team. AI tools can help you build, but a real person must own the entry and receive the prize."
- "What API access do I get?" — "Every registered builder gets a complimentary Coingecko API key with Analyst plan access, free until 31 Dec. Fill in the access form by 12 Dec and we'll email you your key." → **Access form deadline: Dec 12.**
- Multiple tracks allowed with different projects; win once per track.
- Only new work built from Dec 1 onwards (TailHound built Dec 2 — compliant).
- No country or region named as excluded or included anywhere in the 7 FAQ answers; no region restriction stated. Combined with the Terms (no China named), there is no stated bar on a China-based entrant; a real person (XI) must own the entry and receive the prize.
