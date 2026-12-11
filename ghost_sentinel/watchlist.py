from __future__ import annotations

from typing import Any

from .evidence import utc_now

MEGAFILTER_ENDPOINT = "GET /onchain/pools/megafilter"


def parse_watchlist(payload: dict[str, Any], fetched_at: str | None = None) -> dict[str, Any]:
    """Parse a megafilter response into a grounded new-pool watchlist.

    Every row keeps the endpoint + fetched-at timestamp. No verdict is
    invented here: rows are discovery candidates for a full Sentinel memo.
    """
    fetched_at = fetched_at or utc_now()
    included = {}
    for item in payload.get("included") or []:
        included[item.get("id")] = item.get("attributes") or {}

    rows = []
    for pool in payload.get("data") or []:
        attrs = pool.get("attributes") or {}
        rel = pool.get("relationships") or {}
        base_id = ((rel.get("base_token") or {}).get("data") or {}).get("id")
        quote_id = ((rel.get("quote_token") or {}).get("data") or {}).get("id")
        dex_id = ((rel.get("dex") or {}).get("data") or {}).get("id")
        base = included.get(base_id) or {}
        rows.append(
            {
                "pool_name": attrs.get("name"),
                "pool_address": attrs.get("address"),
                "pool_created_at": attrs.get("pool_created_at"),
                "reserve_in_usd": attrs.get("reserve_in_usd"),
                "volume_24h_usd": (attrs.get("volume_usd") or {}).get("h24"),
                "fdv_usd": attrs.get("fdv_usd"),
                "base_token_address": base.get("address")
                or (base_id.split("_", 1)[1] if base_id and "_" in base_id else None),
                "base_token_symbol": base.get("symbol"),
                "dex": dex_id,
                "endpoint": MEGAFILTER_ENDPOINT,
                "fetched_at": fetched_at,
            }
        )
    return {"endpoint": MEGAFILTER_ENDPOINT, "fetched_at": fetched_at, "pools": rows}


def render_watchlist(watchlist: dict[str, Any]) -> str:
    lines = [
        "# GHOST Sentinel Scout — new-pool watchlist (Solana)",
        "",
        f"Fetched at: `{watchlist['fetched_at']}` via `{watchlist['endpoint']}`",
        "",
    ]
    if not watchlist["pools"]:
        lines.append("No new pools matched the filters at fetch time.")
    for row in watchlist["pools"]:
        lines.append(
            f"- {row['pool_name']} | pool `{row['pool_address']}` | "
            f"created `{row['pool_created_at']}` | reserve USD {row['reserve_in_usd']} | "
            f"24h volume USD {row['volume_24h_usd']} | FDV USD {row['fdv_usd']} | "
            f"base token `{row['base_token_address']}` | dex {row['dex']} "
            f"[{row['endpoint']}; fetched `{row['fetched_at']}`]"
        )
    lines.extend(
        [
            "",
            "Discovery only — run a full Sentinel memo on a base token before any decision.",
            "",
            "Data by Coingecko API",
            "",
        ]
    )
    return "\n".join(lines)
