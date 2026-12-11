from __future__ import annotations

from .evidence import EvidenceBundle
from .scorer import ScoreResult
from .verifier import VerificationResult


def _display(value):
    if value is None:
        return "unavailable"
    return str(value)


def render_memo(
    bundle: EvidenceBundle,
    score: ScoreResult,
    verification: VerificationResult,
) -> str:
    name = _display(bundle.value("token_name"))
    symbol = _display(bundle.value("token_symbol"))
    lines = [
        f"# GHOST Sentinel Scout memo: {name} ({symbol})",
        "",
        f"Verdict: **{score.verdict}**",
        f"Risk score: **{score.score}/100**",
        f"Token: `{bundle.token_address}`",
        f"Network: `{bundle.network}`",
        f"Fetched at: `{bundle.fetched_at}`",
    ]
    if bundle.fixture:
        lines.append("Mode: **fixture data for offline testing**")
    lines.extend(["", "## Evidence", ""])

    for metric in bundle.metrics:
        source_note = ""
        if metric.source_updated_at:
            source_note = f"; source updated `{metric.source_updated_at}`"
        lines.append(
            f"- {metric.name}: **{_display(metric.value)} {metric.unit}** "
            f"[{metric.tier}; {metric.endpoint}; fetched `{metric.fetched_at}`{source_note}]"
        )

    lines.extend(["", "## Risk reasons", ""])
    if score.hard_blockers:
        lines.extend(f"- Hard blocker: {item}" for item in score.hard_blockers)
    if score.reasons:
        lines.extend(f"- {item}" for item in score.reasons)
    if not score.hard_blockers and not score.reasons:
        lines.append("- No deterministic risk penalty was triggered.")

    lines.extend(["", "## Verifier", ""])
    lines.append(f"- Status: **{'PASS' if verification.ok else 'FAIL'}**")
    lines.extend(f"- Error: {item}" for item in verification.errors)
    lines.extend(f"- Warning: {item}" for item in verification.warnings)

    lines.extend(
        [
            "",
            "Data by Coingecko API",
            "",
            "This memo is due-diligence evidence, not financial advice.",
        ]
    )
    return "\n".join(lines) + "\n"
