from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from .evidence import EvidenceBundle


@dataclass
class ScoreResult:
    score: int
    verdict: str
    reasons: list[str] = field(default_factory=list)
    hard_blockers: list[str] = field(default_factory=list)


def _number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _pool_age_hours(value):
    if not value:
        return None
    try:
        created = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return max(0.0, (datetime.now(timezone.utc) - created).total_seconds() / 3600)


def score_bundle(bundle: EvidenceBundle) -> ScoreResult:
    score = 100
    reasons: list[str] = []
    blockers: list[str] = []

    liquidity = _number(bundle.value("top_pool_reserve_usd"))
    if liquidity is None:
        score -= 25
        blockers.append("Top-pool liquidity is missing.")
    elif liquidity < 10_000:
        score -= 30
        reasons.append("Top-pool liquidity is very thin.")
    elif liquidity < 50_000:
        score -= 18
        reasons.append("Top-pool liquidity is thin.")
    elif liquidity < 250_000:
        score -= 8
        reasons.append("Top-pool liquidity is moderate.")

    top10 = _number(bundle.value("holder_top_10_percent"))
    if top10 is None:
        score -= 10
        reasons.append("Holder concentration is unavailable.")
    elif top10 >= 70:
        score -= 22
        reasons.append("Top 10 holders control at least 70 percent (may include exchange/pool vaults).")
    elif top10 >= 50:
        # Calibration 5 Dec 2026: wrapped SOL 59.9952% and JUP 64.664% top-10
        # include exchange, bridge, and pool-vault wallets, so concentration
        # alone over-penalised established tokens. Still flagged, not ignored.
        score -= 12
        reasons.append("Top 10 holder concentration is high (may include exchange/pool vaults).")
    elif top10 >= 35:
        score -= 6
        reasons.append("Top 10 holder concentration is elevated (may include exchange/pool vaults).")

    for field_name, label in (
        ("mint_authority", "Mint authority"),
        ("freeze_authority", "Freeze authority"),
    ):
        value = bundle.value(field_name)
        if value == "yes":
            score -= 18
            reasons.append(f"{label} is still live.")
        elif value != "no":
            score -= 8
            reasons.append(f"{label} status is unknown.")

    honeypot = bundle.value("is_honeypot")
    if honeypot is True or honeypot == "yes":
        score -= 45
        blockers.append("Honeypot flag is confirmed.")
    elif honeypot not in (False, "no"):
        score -= 8
        reasons.append("Honeypot status is unknown.")

    developer = _number(bundle.value("developer_holding_percent"))
    if developer is not None:
        if developer >= 20:
            score -= 16
            reasons.append("Developer holding is at least 20 percent.")
        elif developer >= 10:
            score -= 9
            reasons.append("Developer holding is at least 10 percent.")

    gt_score = _number(bundle.value("gt_score"))
    if gt_score is None:
        score -= 8
        reasons.append("GT score is unavailable.")
    elif gt_score < 40:
        score -= 16
        reasons.append("GT score is low.")
    elif gt_score < 65:
        score -= 8
        reasons.append("GT score is moderate.")

    age_hours = _pool_age_hours(bundle.value("top_pool_created_at"))
    if age_hours is not None:
        if age_hours < 1:
            score -= 14
            reasons.append("Top pool is less than one hour old.")
        elif age_hours < 24:
            score -= 8
            reasons.append("Top pool is less than one day old.")

    volume = _number(bundle.value("top_pool_volume_24h_usd"))
    if liquidity and volume is not None:
        ratio = volume / liquidity
        if ratio < 0.02:
            score -= 8
            reasons.append("24 hour volume is weak relative to liquidity.")
        elif ratio > 5 and liquidity < 1_000_000:
            # Calibration 5 Dec 2026: SOL/USDC turned over ~16x its reserve in
            # 24h; on a deep pool that is normal major-pair turnover, not a
            # risk signal. Extreme churn only penalised on thin pools, where
            # it suggests wash/spoof activity.
            score -= 6
            reasons.append("24 hour volume is extremely high relative to thin liquidity.")

    buys = _number(bundle.value("top_pool_buys_24h"))
    sells = _number(bundle.value("top_pool_sells_24h"))
    if buys is not None and sells is not None and buys + sells >= 20:
        sell_share = sells / (buys + sells)
        if sell_share >= 0.7:
            score -= 10
            reasons.append("Recent pool transactions are sell-heavy.")

    change = _number(bundle.value("price_change_24h_percent"))
    if change is not None and abs(change) >= 100:
        score -= 10
        reasons.append("24 hour price movement is extreme.")
    elif change is not None and abs(change) >= 50:
        score -= 6
        reasons.append("24 hour price movement is sharp.")

    score = max(0, min(100, score))
    if blockers or score < 45:
        verdict = "REJECT"
    elif score < 75:
        verdict = "WATCH"
    else:
        verdict = "PASS"
    return ScoreResult(score=score, verdict=verdict, reasons=reasons, hard_blockers=blockers)
