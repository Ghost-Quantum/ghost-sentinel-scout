# GHOST Sentinel Scout

GHOST Sentinel Scout is a grounded Solana token due-diligence agent built for
the Superteam Long Tail AI Agents track. It uses CoinGecko onchain token, pool,
holder, security, price, volume, and activity data to produce PASS / WATCH /
REJECT memos where every number traces to an endpoint and timestamp.

Data by Coingecko API

## The problem

Solana token research is full of unsupported claims: screenshots without
sources, scores without inputs, and "safe" labels with no evidence behind
them. Checking a token by hand means stitching together holder distribution,
mint and freeze authority, honeypot status, pool liquidity, and trading
activity from several endpoints, then remembering which number came from
where and when.

GHOST Sentinel Scout automates that check as a read-only pipeline. Every
value in the memo carries the endpoint it came from and the time it was
fetched, the risk score is deterministic (same evidence, same score), and a
verifier gate refuses to publish claims the evidence does not support. The
output is a PASS / WATCH / REJECT memo a reviewer can audit line by line.

## Requirements

- Python 3.10 or newer. Standard library only, no packages to install.
- A CoinGecko API key for live runs (your own key, in your environment).
  The offline fixture and the test suite need no key and no network.

## What it does

- Fetches token info, holder distribution, mint and freeze authority, honeypot
  status, GT score, top pools, liquidity reserve, volume, transactions, price,
  and 24 hour movement.
- Converts every displayed value into evidence with token identity, network,
  endpoint, fetched-at timestamp, unit, and evidence tier.
- Scores risk deterministically across liquidity, concentration, authority,
  developer holding, pool age, activity, and sharp movement.
- Runs a verifier gate that blocks unsupported, stale, inconsistent, or
  fabricated claims.
- Renders a grounded memo with CoinGecko attribution.

It does not trade, sign, connect a wallet, move funds, or predict price.

## Verdicts

- **PASS** — no hard blockers and the deterministic risk score clears the
  threshold on the evidence fetched.
- **WATCH** — no hard blocker, but risk reasons (thin liquidity, holder
  concentration, sharp movement, and similar) need a human look.
- **REJECT** — a hard blocker is present, for example a honeypot flag or
  missing liquidity data. Unknown security status is never treated as safe.

A verdict is a due-diligence summary of the fetched evidence at that
timestamp, not financial advice and not a prediction.

## Run offline fixture

```bash
python3 -m ghost_sentinel.cli --fixture fixtures/sample-token.json
```

Fixture output is labelled as fixture data and is not presented as live data.

## Run live

Set your own CoinGecko API key in your local environment. Never commit it.

```bash
export COINGECKO_API_KEY="your-key-here"
python3 -m ghost_sentinel.cli So11111111111111111111111111111111111111112
```

## New-pool watchlist

Discovery mode over CoinGecko megafilter (Solana pools created in the last
24 hours by default). Discovery only — run a full memo on a base token
before any decision.

```bash
python3 -m ghost_sentinel.cli --watchlist --max-age-hours 24 --min-reserve-usd 10000
```

## Live demo

Static demo pages are in `docs/` (published via GitHub Pages): `index.html`, `demo-live.html` (snapshot dated 2026-12-05, labelled not live), `demo-fixture.html`.

## HTML demo

```bash
python3 -m ghost_sentinel.cli So11111111111111111111111111111111111111112 --watchlist --html demo/demo.html
```

Writes a self-contained local page (verdict, evidence table with endpoint
and timestamp per metric, risk reasons, verifier status, watchlist).
Data by Coingecko API appears wherever data is shown.

## Screenshots

![Live wrapped SOL memo with watchlist](screenshots/demo-live.png)

![Offline fixture memo](screenshots/demo-fixture.png)

## Test

```bash
python3 -m unittest discover -s tests -v
```

The suite runs fully offline against `fixtures/sample-token.json` and covers
the fixture PASS path, honeypot and missing-liquidity REJECT paths, the
verifier blocking unsupported claims, pool selection preferring real
activity over a spoofed reserve, liquidity-turnover calibration, watchlist
parsing/rendering, and HTML demo attribution. Expected result: 8 tests, OK.

## Limitations

- Solana only. Other networks are out of scope.
- Live quality depends on CoinGecko onchain coverage for the token; missing
  fields are reported as unknown or missing, never filled in.
- The score is a deterministic heuristic over the fetched evidence, not an
  audit of the token contract and not a guarantee about future behavior.
- Fixture and demo pages are labelled snapshots, not live data.

## How CoinGecko API is used

- Token info: `GET /onchain/networks/solana/tokens/{address}/info`
- Top pools: `GET /onchain/networks/solana/tokens/{address}/pools`
- Token price: `GET /onchain/simple/networks/solana/token_price/{address}`
- New-pool discovery: `GET /onchain/pools/megafilter` (networks=solana)

CoinGecko data drives the evidence bundle, deterministic risk score, verifier
gate, and final memo. Attribution is shown wherever data appears.

## How Solana is used

The agent analyzes Solana token and DEX pool addresses, Solana holder
distribution, mint and freeze authority, pool reserve, volume, and transaction
activity. Solana is the chain under investigation, not a decorative label.

## Safety

- Read-only data pipeline.
- No wallet connection.
- No trading or fund movement.
- Unknown security status is labelled unknown, never safe.
- API keys stay in local environment or Secure Vault and never enter the repo.
