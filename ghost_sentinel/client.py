from __future__ import annotations

import json
import os
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

CONNECTOR_HELPER = Path.home() / "workspace/custom-connectors/custom.coingecko/bin/client.py"
BASE_URL = "https://pro-api.coingecko.com/api/v3"


class CoinGeckoClient:
    """Read-only CoinGecko client.

    In Orion's lab it calls the registered connector helper so the real key
    stays in Secure Vault. In a public checkout it uses COINGECKO_API_KEY from
    the local environment.
    """

    def __init__(self, network: str = "solana"):
        self.network = network

    def _connector(self, command: str, address: str | None = None, extra=None):
        argv = ["python3", str(CONNECTOR_HELPER), command]
        if address:
            argv.append(address)
        argv += ["--network", self.network] + list(extra or [])
        result = subprocess.run(
            argv, check=True, capture_output=True, text=True, timeout=45
        )
        return json.loads(result.stdout)

    def _direct(self, path: str, params=None):
        key = os.environ.get("COINGECKO_API_KEY")
        if not key:
            raise RuntimeError("COINGECKO_API_KEY is not set and connector helper is unavailable")
        query = urllib.parse.urlencode(params or {})
        url = BASE_URL + path + (("?" + query) if query else "")
        request = urllib.request.Request(
            url,
            headers={"Accept": "application/json", "x-cg-pro-api-key": key},
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"CoinGecko HTTP {exc.code}") from exc

    def _get(self, command: str, address: str, path: str, params=None):
        if CONNECTOR_HELPER.exists():
            return self._connector(command, address)
        return self._direct(path, params)

    def token_info(self, address: str):
        quoted = urllib.parse.quote(address, safe="")
        return self._get(
            "token-info",
            address,
            f"/onchain/networks/{self.network}/tokens/{quoted}/info",
        )

    def token_pools(self, address: str):
        quoted = urllib.parse.quote(address, safe="")
        return self._get(
            "token-pools",
            address,
            f"/onchain/networks/{self.network}/tokens/{quoted}/pools",
        )

    def token_price(self, address: str):
        quoted = urllib.parse.quote(address, safe="")
        return self._get(
            "token-price",
            address,
            f"/onchain/simple/networks/{self.network}/token_price/{quoted}",
            {"include_24hr_price_change": "true"},
        )


    def megafilter_new_pools(self, max_age_hours=24, min_reserve_usd=None, min_volume_usd=None):
        """New-pool discovery: GET /onchain/pools/megafilter (read-only)."""
        params = {
            "networks": self.network,
            "pool_created_hour_max": max_age_hours,
            "sort": "h24_volume_usd_desc",
            "page": 1,
            "include": "base_token,quote_token,dex,network",
        }
        extra = ["--pool-created-hour-max", str(max_age_hours)]
        if min_reserve_usd is not None:
            params["reserve_in_usd_min"] = min_reserve_usd
            extra += ["--reserve-in-usd-min", str(min_reserve_usd)]
        if min_volume_usd is not None:
            params["h24_volume_usd_min"] = min_volume_usd
            extra += ["--h24-volume-usd-min", str(min_volume_usd)]
        if CONNECTOR_HELPER.exists():
            return self._connector("megafilter", extra=extra)
        return self._direct("/onchain/pools/megafilter", params)
