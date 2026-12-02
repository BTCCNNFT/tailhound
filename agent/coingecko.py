"""CoinGecko public API client (keyless by default; pro key via env).

Endpoints used (all verified live 2026-12-02 from this environment):
  GET /ping
  GET /search/trending
  GET /onchain/networks/{network}/new_pools?page=N
  GET /onchain/networks/{network}/pools/{address}
  GET /onchain/simple/networks/{network}/token_price/{addresses}?include_24hr_price_change=true

Rate-limit policy: on HTTP 429, back off and retry (config.RETRY_BACKOFF_S).
Every response is cached in-memory per run so a cycle never calls the same
URL twice.
"""
import time

import requests

import config


class CoinGecko:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "User-Agent": "TailHound/0.1 (Long Tail hackathon entry; research agent)",
        })
        if config.COINGECKO_API_KEY:
            # Pro API uses a different host + header; only when a key is provided.
            self.base = "https://pro-api.coingecko.com/api/v3"
            self.session.headers.update({"x-cg-pro-api-key": config.COINGECKO_API_KEY})
        else:
            self.base = config.COINGECKO_BASE
        self._cache = {}

    def get(self, path, params=None):
        url = self.base + path
        key = (url, tuple(sorted((params or {}).items())))
        if key in self._cache:
            return self._cache[key]
        last_err = None
        for wait in [0] + config.RETRY_BACKOFF_S:
            if wait:
                time.sleep(wait)
            try:
                r = self.session.get(url, params=params, timeout=config.REQUEST_TIMEOUT)
            except requests.RequestException as e:
                last_err = e
                continue
            if r.status_code == 429:
                last_err = RuntimeError(f"429 rate-limited on {path}")
                continue
            r.raise_for_status()
            data = r.json()
            self._cache[key] = data
            return data
        raise last_err or RuntimeError(f"GET {path} failed")

    def ping(self):
        return self.get("/ping")

    def trending(self):
        return self.get("/search/trending")

    def new_pools(self, network=config.NETWORK, page=1):
        return self.get(f"/onchain/networks/{network}/new_pools",
                        params={"page": page})

    def pool(self, network, address):
        return self.get(f"/onchain/networks/{network}/pools/{address}")

    def pools_multi(self, network, addresses):
        """Batch pool fetch (one call). Keyless tier may 401/429 — callers
        must degrade gracefully; with an Analyst key this just works."""
        return self.get(f"/onchain/networks/{network}/pools/multi/{','.join(addresses)}")

    def token_price(self, network, addresses, include_24h_change=True):
        params = {}
        if include_24h_change:
            params["include_24hr_price_change"] = "true"
        return self.get(
            f"/onchain/simple/networks/{network}/token_price/{','.join(addresses)}",
            params=params)
