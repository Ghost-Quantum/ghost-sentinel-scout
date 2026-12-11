# GHOST Sentinel Scout

GHOST Sentinel Scout is a grounded Solana token due-diligence agent built for
the Superteam Long Tail AI Agents track. It uses CoinGecko onchain token, pool,
holder, security, price, volume, and activity data to produce PASS / WATCH /
REJECT memos where every number traces to an endpoint and timestamp.

Data by Coingecko API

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
