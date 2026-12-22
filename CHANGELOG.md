# Changelog

## v0.1.0 — 2026-12-22

First tagged release. This packages the existing state of the project; it
does not add new analysis features.

Included:

- Read-only Solana token due-diligence pipeline over CoinGecko onchain data
  (token info, top pools, token price, new-pool megafilter discovery).
- Evidence bundle where every value carries endpoint, fetched-at timestamp,
  unit, and evidence tier.
- Deterministic risk scorer producing PASS / WATCH / REJECT verdicts with
  named risk reasons and hard blockers.
- Verifier gate that blocks unsupported, stale, or inconsistent claims.
- CLI with live mode, offline fixture mode, new-pool watchlist mode, and a
  self-contained HTML demo page. CoinGecko attribution wherever data shows.
- Static demo pages under `docs/` and screenshots under `screenshots/`.
- Offline test suite: 8 tests, run with
  `python3 -m unittest discover -s tests -v`.
- README expanded with the problem statement, requirements, verdict
  meanings, test coverage, and limitations.

Not included / honest scope:

- No trading, wallet connection, signing, or price prediction.
- Solana only; live runs need your own CoinGecko API key.
- No claim of program acceptance, users, or adoption.
