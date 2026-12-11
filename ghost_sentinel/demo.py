from __future__ import annotations

import html

from .evidence import EvidenceBundle
from .scorer import ScoreResult
from .verifier import VerificationResult

VERDICT_COLORS = {"PASS": "#1a7f37", "WATCH": "#b58900", "REJECT": "#b42318"}


def render_html(
    bundle: EvidenceBundle,
    score: ScoreResult,
    verification: VerificationResult,
    watchlist: dict | None = None,
) -> str:
    """Self-contained local demo page. No external assets, no publishing."""
    esc = html.escape
    name = esc(str(bundle.value("token_name") or "unknown"))
    symbol = esc(str(bundle.value("token_symbol") or ""))
    color = VERDICT_COLORS.get(score.verdict, "#333")
    mode = "Fixture data (offline)" if bundle.fixture else "Live CoinGecko data"
    rows = []
    for m in bundle.metrics:
        value = "unavailable" if m.value is None else str(m.value)
        src = f"<br><small>source updated {esc(str(m.source_updated_at))}</small>" if m.source_updated_at else ""
        rows.append(
            f"<tr><td>{esc(m.name)}</td><td><strong>{esc(value)}</strong> {esc(m.unit)}</td>"
            f"<td>{esc(m.tier)}</td><td><code>{esc(m.endpoint)}</code><br>"
            f"<small>fetched {esc(m.fetched_at)}</small>{src}</td></tr>"
        )
    reasons = "".join(f"<li>{esc(r)}</li>" for r in score.hard_blockers + score.reasons)
    if not reasons:
        reasons = "<li>No deterministic risk penalty was triggered.</li>"
    watch_html = ""
    if watchlist:
        wrows = "".join(
            "<tr>"
            f"<td>{esc(str(r['pool_name']))}</td><td>{esc(str(r['pool_created_at']))}</td>"
            f"<td>{esc(str(r['reserve_in_usd']))}</td><td>{esc(str(r['volume_24h_usd']))}</td>"
            f"<td><code>{esc(str(r['base_token_address']))}</code></td></tr>"
            for r in watchlist["pools"]
        )
        watch_html = f"""
<h2>New-pool watchlist (Solana)</h2>
<p><code>{esc(watchlist['endpoint'])}</code> · fetched {esc(watchlist['fetched_at'])}</p>
<table><tr><th>Pool</th><th>Created</th><th>Reserve USD</th><th>24h volume USD</th><th>Base token</th></tr>{wrows}</table>
<p>Data by Coingecko API</p>"""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>GHOST Sentinel Scout — {name} ({symbol})</title>
<style>
body{{font-family:system-ui,sans-serif;margin:2rem auto;max-width:960px;padding:0 1rem;color:#111}}
.verdict{{display:inline-block;padding:.4rem 1rem;border-radius:8px;color:#fff;background:{color};font-weight:700}}
table{{border-collapse:collapse;width:100%;font-size:.9rem}}
td,th{{border:1px solid #ddd;padding:.4rem;text-align:left;vertical-align:top}}
code{{font-size:.8rem;word-break:break-all}}
</style></head><body>
<h1>GHOST Sentinel Scout</h1>
<p>Solana token due-diligence agent · {esc(mode)}</p>
<h2>{name} ({symbol})</h2>
<p><span class="verdict">{esc(score.verdict)} · {score.score}/100</span></p>
<p>Token <code>{esc(bundle.token_address)}</code> · network <code>{esc(bundle.network)}</code>
· fetched {esc(bundle.fetched_at)}</p>
<p>Data by Coingecko API</p>
<h2>Evidence</h2>
<table><tr><th>Metric</th><th>Value</th><th>Tier</th><th>Source</th></tr>{''.join(rows)}</table>
<p>Data by Coingecko API</p>
<h2>Risk reasons</h2><ul>{reasons}</ul>
<h2>Verifier</h2>
<p>Status: <strong>{'PASS' if verification.ok else 'FAIL'}</strong></p>
{''.join(f'<p>Error: {esc(e)}</p>' for e in verification.errors)}
{''.join(f'<p>Warning: {esc(w)}</p>' for w in verification.warnings)}
{watch_html}
<footer><p>Data by Coingecko API</p>
<p>Due-diligence evidence, not financial advice. No trading, no wallet, no fund movement.</p></footer>
</body></html>
"""
