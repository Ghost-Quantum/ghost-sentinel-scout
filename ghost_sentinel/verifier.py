from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from .evidence import EvidenceBundle

FORBIDDEN_CLAIMS = (
    "will pump",
    "guaranteed",
    "insider",
    "safe investment",
    "risk free",
    "risk-free",
)


@dataclass
class VerificationResult:
    ok: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _parse_time(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def verify_bundle(bundle: EvidenceBundle, memo: str = "") -> VerificationResult:
    errors: list[str] = []
    warnings: list[str] = []

    if not bundle.metrics:
        errors.append("Evidence bundle has no metrics.")

    for metric in bundle.metrics:
        if not metric.endpoint:
            errors.append(f"Metric {metric.name} has no endpoint.")
        if not metric.fetched_at:
            errors.append(f"Metric {metric.name} has no fetched-at timestamp.")
        if metric.token_address != bundle.token_address:
            errors.append(f"Metric {metric.name} token identity does not match the bundle.")
        if metric.network != bundle.network:
            errors.append(f"Metric {metric.name} network does not match the bundle.")
        if metric.value is None and metric.tier == "CONFIRMED":
            errors.append(f"Metric {metric.name} is missing but marked CONFIRMED.")

    holder_metric = bundle.get("holder_top_10_percent")
    if holder_metric and holder_metric.source_updated_at:
        updated = _parse_time(holder_metric.source_updated_at)
        fetched = _parse_time(bundle.fetched_at)
        if updated and fetched and (fetched - updated).total_seconds() > 7 * 24 * 3600:
            warnings.append("Holder distribution is more than seven days old.")

    lower_memo = memo.lower()
    for phrase in FORBIDDEN_CLAIMS:
        if phrase in lower_memo:
            errors.append(f"Memo contains unsupported claim: {phrase}.")
    if memo and "data by coingecko api" not in lower_memo:
        errors.append("Memo is missing CoinGecko attribution.")
    if bundle.fixture and memo and "fixture" not in lower_memo:
        errors.append("Fixture memo is not labelled as fixture data.")

    return VerificationResult(ok=not errors, errors=errors, warnings=warnings)
