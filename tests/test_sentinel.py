import copy
import json
import unittest
from pathlib import Path

from ghost_sentinel.cli import load_fixture
from ghost_sentinel.memo import render_memo
from ghost_sentinel.pipeline import build_bundle
from ghost_sentinel.scorer import score_bundle
from ghost_sentinel.verifier import verify_bundle

FIXTURE = Path(__file__).parents[1] / "fixtures" / "sample-token.json"


class SentinelTests(unittest.TestCase):
    def test_fixture_passes(self):
        bundle = load_fixture(FIXTURE)
        score = score_bundle(bundle)
        memo = render_memo(bundle, score, verify_bundle(bundle))
        verification = verify_bundle(bundle, memo)
        self.assertEqual(score.verdict, "PASS")
        self.assertTrue(verification.ok, verification.errors)
        self.assertIn("Data by Coingecko API", memo)
        self.assertIn("fixture", memo.lower())

    def test_honeypot_rejects(self):
        payload = json.loads(FIXTURE.read_text())
        payload["token_info"]["data"]["attributes"]["is_honeypot"] = "yes"
        bundle = build_bundle(
            payload["token_address"],
            payload["token_info"],
            payload["token_pools"],
            payload["token_price"],
            fetched_at=payload["fetched_at"],
            fixture=True,
        )
        score = score_bundle(bundle)
        self.assertEqual(score.verdict, "REJECT")
        self.assertTrue(score.hard_blockers)

    def test_missing_liquidity_rejects(self):
        payload = json.loads(FIXTURE.read_text())
        payload = copy.deepcopy(payload)
        payload["token_pools"]["data"][0]["attributes"]["reserve_in_usd"] = None
        bundle = build_bundle(
            payload["token_address"],
            payload["token_info"],
            payload["token_pools"],
            payload["token_price"],
            fetched_at=payload["fetched_at"],
            fixture=True,
        )
        self.assertEqual(score_bundle(bundle).verdict, "REJECT")

    def test_verifier_blocks_unsupported_claim(self):
        bundle = load_fixture(FIXTURE)
        result = verify_bundle(bundle, "This will pump. Data by Coingecko API. fixture")
        self.assertFalse(result.ok)


if __name__ == "__main__":
    unittest.main()


class CalibrationTests(unittest.TestCase):
    def _bundle_with_pools(self, pools):
        payload = json.loads(FIXTURE.read_text())
        payload["token_pools"] = {"data": pools}
        return build_bundle(
            payload["token_address"], payload["token_info"], payload["token_pools"],
            payload["token_price"], fetched_at=payload["fetched_at"], fixture=True,
        )

    def test_pool_selection_prefers_activity_over_spoofed_reserve(self):
        addr = "So11111111111111111111111111111111111111112"
        pools = [
            {"attributes": {"name": "FAKE / SOL", "address": "fake", "reserve_in_usd": "8100000000",
                            "volume_usd": {"h24": "500"}, "transactions": {"h24": {"buys": 1, "sells": 1}},
                            "pool_created_at": "2024-01-01T00:00:00Z"},
             "relationships": {"quote_token": {"data": {"id": f"solana_{addr}"}}}},
            {"attributes": {"name": "SOL / USDC", "address": "real", "reserve_in_usd": "13000000",
                            "volume_usd": {"h24": "200000000"}, "transactions": {"h24": {"buys": 100, "sells": 90}},
                            "pool_created_at": "2024-01-01T00:00:00Z"},
             "relationships": {"base_token": {"data": {"id": f"solana_{addr}"}}}},
        ]
        bundle = self._bundle_with_pools(pools)
        self.assertEqual(bundle.value("top_pool_name"), "SOL / USDC")
        self.assertEqual(bundle.value("top_pool_token_role"), "base")

    def test_deep_pool_turnover_not_penalised_thin_pool_is(self):
        from ghost_sentinel.evidence import EvidenceBundle
        def make(reserve, volume):
            b = EvidenceBundle(token_address="x", network="solana", fetched_at="2026-12-05T00:00:00Z")
            for name, val in [("top_pool_reserve_usd", reserve), ("top_pool_volume_24h_usd", volume),
                              ("holder_top_10_percent", "10"), ("mint_authority", "no"),
                              ("freeze_authority", "no"), ("is_honeypot", "no"), ("gt_score", 90)]:
                b.add(name, val, "u", "GET /x")
            return score_bundle(b)
        deep = make("13000000", "200000000")
        thin = make("20000", "400000")
        self.assertFalse(any("volume" in r for r in deep.reasons))
        self.assertTrue(any("thin liquidity" in r for r in thin.reasons))

    def test_watchlist_parse_and_render(self):
        from ghost_sentinel.watchlist import parse_watchlist, render_watchlist
        payload = {"data": [{"attributes": {"name": "NEW / SOL", "address": "pool1",
                    "pool_created_at": "2026-12-05T08:00:00Z", "reserve_in_usd": "50000",
                    "volume_usd": {"h24": "120000"}, "fdv_usd": "900000"},
                    "relationships": {"base_token": {"data": {"id": "solana_NewTokenAddr"}},
                                      "dex": {"data": {"id": "raydium"}}}}],
                   "included": [{"id": "solana_NewTokenAddr",
                                 "attributes": {"address": "NewTokenAddr", "symbol": "NEW"}}]}
        wl = parse_watchlist(payload, fetched_at="2026-12-05T09:00:00Z")
        self.assertEqual(wl["pools"][0]["base_token_address"], "NewTokenAddr")
        text = render_watchlist(wl)
        self.assertIn("Data by Coingecko API", text)
        self.assertIn("megafilter", text)

    def test_html_demo_attribution_and_escaping(self):
        from ghost_sentinel.demo import render_html
        bundle = load_fixture(FIXTURE)
        score = score_bundle(bundle)
        page = render_html(bundle, score, verify_bundle(bundle))
        self.assertGreaterEqual(page.count("Data by Coingecko API"), 3)
        self.assertIn("PASS", page)
        self.assertIn("Fixture data", page)
