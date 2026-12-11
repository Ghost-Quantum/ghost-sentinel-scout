from __future__ import annotations

from typing import Any

from .evidence import EvidenceBundle, utc_now

TOKEN_INFO_ENDPOINT = "GET /onchain/networks/{network}/tokens/{address}/info"
TOKEN_POOLS_ENDPOINT = "GET /onchain/networks/{network}/tokens/{address}/pools"
TOKEN_PRICE_ENDPOINT = "GET /onchain/simple/networks/{network}/token_price/{address}"


def _attrs(payload: dict[str, Any]) -> dict[str, Any]:
    data = payload.get("data") or {}
    return data.get("attributes") or {}


def build_bundle(
    token_address: str,
    token_info: dict[str, Any],
    token_pools: dict[str, Any],
    token_price: dict[str, Any],
    network: str = "solana",
    fetched_at: str | None = None,
    fixture: bool = False,
) -> EvidenceBundle:
    bundle = EvidenceBundle(
        token_address=token_address,
        network=network,
        fetched_at=fetched_at or utc_now(),
        raw={"token_info": token_info, "token_pools": token_pools, "token_price": token_price},
        fixture=fixture,
    )

    info = _attrs(token_info)
    holders = info.get("holders") or {}
    distribution = holders.get("distribution_percentage") or {}
    holder_updated = holders.get("last_updated")

    bundle.add("token_name", info.get("name"), "text", TOKEN_INFO_ENDPOINT)
    bundle.add("token_symbol", info.get("symbol"), "text", TOKEN_INFO_ENDPOINT)
    bundle.add("gt_score", info.get("gt_score"), "score", TOKEN_INFO_ENDPOINT)
    bundle.add("gt_verified", info.get("gt_verified"), "boolean", TOKEN_INFO_ENDPOINT)
    bundle.add("holder_count", holders.get("count"), "count", TOKEN_INFO_ENDPOINT, source_updated_at=holder_updated)
    bundle.add(
        "holder_top_10_percent",
        distribution.get("top_10"),
        "percent",
        TOKEN_INFO_ENDPOINT,
        source_updated_at=holder_updated,
    )
    bundle.add("mint_authority", info.get("mint_authority"), "status", TOKEN_INFO_ENDPOINT)
    bundle.add("freeze_authority", info.get("freeze_authority"), "status", TOKEN_INFO_ENDPOINT)
    bundle.add("is_honeypot", info.get("is_honeypot"), "status", TOKEN_INFO_ENDPOINT)
    bundle.add(
        "developer_holding_percent",
        info.get("developer_holding_percentage"),
        "percent",
        TOKEN_INFO_ENDPOINT,
    )

    pools = token_pools.get("data") or []

    def _float(value):
        try:
            return float(value or 0)
        except (TypeError, ValueError):
            return 0.0

    def pool_role(item):
        rel = item.get("relationships") or {}
        for role in ("base_token", "quote_token"):
            rel_id = ((rel.get(role) or {}).get("data") or {}).get("id", "")
            if rel_id.endswith(token_address):
                return role.replace("_token", "")
        return "unknown"

    # Calibration 5 Dec 2026: ranking by reserve alone selected a spoofed
    # MONERO/USDC pool (reserve_in_usd ~8.1B, negligible activity) for USDC.
    # Reserve can be inflated by a fake pair token, so rank pools that
    # actually involve this token by 24h volume (real activity), preferring
    # pools where the token is the base token when volumes are comparable
    # only via the sort key below; reserve is still scored separately.
    involving = [item for item in pools if pool_role(item) != "unknown"] or pools

    def activity(item):
        attrs = item.get("attributes") or {}
        volume = _float((attrs.get("volume_usd") or {}).get("h24"))
        return (volume, _float(attrs.get("reserve_in_usd")))

    top_pool = max(involving, key=activity) if involving else {}
    top_role = pool_role(top_pool) if top_pool else None
    pool = top_pool.get("attributes") or {}
    transactions = (pool.get("transactions") or {}).get("h24") or {}
    volume = pool.get("volume_usd") or {}

    bundle.add("top_pool_address", pool.get("address"), "address", TOKEN_POOLS_ENDPOINT)
    bundle.add("top_pool_name", pool.get("name"), "text", TOKEN_POOLS_ENDPOINT)
    bundle.add("top_pool_token_role", top_role, "text", TOKEN_POOLS_ENDPOINT)
    bundle.add("top_pool_created_at", pool.get("pool_created_at"), "timestamp", TOKEN_POOLS_ENDPOINT)
    bundle.add("top_pool_reserve_usd", pool.get("reserve_in_usd"), "USD", TOKEN_POOLS_ENDPOINT)
    bundle.add("top_pool_volume_24h_usd", volume.get("h24"), "USD", TOKEN_POOLS_ENDPOINT)
    _reserve = _float(pool.get("reserve_in_usd"))
    _volume = _float(volume.get("h24"))
    bundle.add(
        "top_pool_volume_reserve_ratio",
        round(_volume / _reserve, 4) if _reserve else None,
        "ratio",
        TOKEN_POOLS_ENDPOINT,
    )
    bundle.add("top_pool_buys_24h", transactions.get("buys"), "count", TOKEN_POOLS_ENDPOINT)
    bundle.add("top_pool_sells_24h", transactions.get("sells"), "count", TOKEN_POOLS_ENDPOINT)
    bundle.add("fdv_usd", pool.get("fdv_usd"), "USD", TOKEN_POOLS_ENDPOINT)
    bundle.add("market_cap_usd", pool.get("market_cap_usd"), "USD", TOKEN_POOLS_ENDPOINT)

    price_attrs = _attrs(token_price)
    prices = price_attrs.get("token_prices") or {}
    changes = price_attrs.get("h24_price_change_percentage") or {}
    bundle.add("price_usd", prices.get(token_address), "USD", TOKEN_PRICE_ENDPOINT)
    bundle.add(
        "price_change_24h_percent",
        changes.get(token_address),
        "percent",
        TOKEN_PRICE_ENDPOINT,
    )
    return bundle
