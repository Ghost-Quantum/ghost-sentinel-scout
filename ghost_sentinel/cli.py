from __future__ import annotations

import argparse
import json
from pathlib import Path

from .client import CoinGeckoClient
from .demo import render_html
from .watchlist import parse_watchlist, render_watchlist
from .memo import render_memo
from .pipeline import build_bundle
from .scorer import score_bundle
from .verifier import verify_bundle


def load_fixture(path: Path):
    payload = json.loads(path.read_text(encoding="utf-8"))
    return build_bundle(
        token_address=payload["token_address"],
        token_info=payload["token_info"],
        token_pools=payload["token_pools"],
        token_price=payload["token_price"],
        network=payload.get("network", "solana"),
        fetched_at=payload.get("fetched_at"),
        fixture=True,
    )


def load_live(address: str, network: str):
    client = CoinGeckoClient(network=network)
    return build_bundle(
        token_address=address,
        token_info=client.token_info(address),
        token_pools=client.token_pools(address),
        token_price=client.token_price(address),
        network=network,
        fixture=False,
    )


def main():
    parser = argparse.ArgumentParser(description="GHOST Sentinel Scout")
    parser.add_argument("address", nargs="?", help="Solana token address")
    parser.add_argument("--network", default="solana")
    parser.add_argument("--fixture", type=Path, help="Offline fixture JSON")
    parser.add_argument("--json", action="store_true", help="Print evidence JSON instead of memo")
    parser.add_argument("--html", type=Path, help="Write a local HTML demo page to this path")
    parser.add_argument("--watchlist", action="store_true", help="New-pool watchlist mode (megafilter)")
    parser.add_argument("--max-age-hours", type=float, default=24)
    parser.add_argument("--min-reserve-usd", type=float, default=None)
    parser.add_argument("--min-volume-usd", type=float, default=None)
    args = parser.parse_args()

    if args.watchlist and not args.address and not args.fixture:
        client = CoinGeckoClient(network=args.network)
        watchlist = parse_watchlist(
            client.megafilter_new_pools(args.max_age_hours, args.min_reserve_usd, args.min_volume_usd)
        )
        print(json.dumps(watchlist, indent=2, sort_keys=True) if args.json else render_watchlist(watchlist), end="")
        return 0

    if args.fixture:
        bundle = load_fixture(args.fixture)
    elif args.address:
        bundle = load_live(args.address, args.network)
    else:
        parser.error("provide a token address or --fixture")

    score = score_bundle(bundle)
    preliminary = render_memo(bundle, score, verify_bundle(bundle))
    verification = verify_bundle(bundle, preliminary)
    memo = render_memo(bundle, score, verification)

    watchlist = None
    if args.watchlist:
        client = CoinGeckoClient(network=args.network)
        watchlist = parse_watchlist(
            client.megafilter_new_pools(args.max_age_hours, args.min_reserve_usd, args.min_volume_usd)
        )
    if args.html:
        args.html.write_text(render_html(bundle, score, verification, watchlist), encoding="utf-8")
        print(f"HTML demo written to {args.html}")
    if args.json:
        print(
            json.dumps(
                {
                    "evidence": bundle.to_dict(),
                    "score": score.__dict__,
                    "verification": verification.__dict__,
                },
                indent=2,
                sort_keys=True,
            )
        )
    else:
        print(memo, end="")
    return 0 if verification.ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
