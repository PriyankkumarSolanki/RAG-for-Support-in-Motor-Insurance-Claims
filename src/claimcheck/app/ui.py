"""Handler console presentation (D74): the HTML pieces of the white institutional theme, kept apart from the Streamlit page
so they test offline.

Everything here is presentation. No function changes what a record says: values from a record are escaped and shown as
recorded (numbers get thousands separators; the cost keeps five decimals, with the exact value in the tooltip).

**Design language:**
- **Bands:** a white canvas, a full-width dark hero with stacked summary cards, a soft grey band behind the panels, a dark
  closing band, then a white footer.
- **One accent:** blue marks the wordmark, primary buttons and links only.
- **Shapes:** pill buttons and badges, 24px cards with a 1px hairline, circles for icon plates.
- **Type:** Inter at weight 400 for headlines (never bold); JetBrains Mono for every number.
- **Status:** green and red appear only as text or a dot (self-service, escalation), never as a fill.
"""
from __future__ import annotations

from collections import Counter
from html import escape
from pathlib import Path

CSS = Path(__file__).with_name("theme.css")
DISCLAIMER = "Research prototype — fictional policy and data — not insurance advice."


def css() -> str:
    return f"<style>{CSS.read_text(encoding='utf-8')}</style>"


def _e(v) -> str:
    return escape("" if v is None else str(v))


def _num(v, fmt: str = "{:,}") -> str:
    return "—" if v is None else fmt.format(v)


def badge(text: str, dark: bool = False) -> str:
    return f'<span class="cc-badge{" cc-badge--dark" if dark else ""}">{_e(text)}</span>'


def section(number: int | None, label: str, title: str, anchor: str | None = None) -> str:
    """Badge ("01 · LABEL") above a card title; `anchor` gives the hero's buttons somewhere to jump to."""
    tag = f"{number:02d} · {label}" if number is not None else label
    aid = f' id="{_e(anchor)}"' if anchor else ""
    return f'<div class="cc-section"{aid}>{badge(tag)}<div class="cc-title">{_e(title)}</div></div>'


def nav(live: bool, system_label: str) -> str:
    mode = ('<span class="cc-mode cc-mode--live"><span class="cc-dot cc-dot--down"></span>Live<span class="cc-mode-more"> · paid API calls</span></span>'
            if live else '<span class="cc-mode"><span class="cc-dot cc-dot--up"></span>Replay<span class="cc-mode-more"> · no API calls</span></span>')
    return (f'<nav class="cc-nav" id="top"><div class="cc-brand"><span class="cc-mark">C</span>ClaimCheck</div>'
            f'<div class="cc-links"><span>Handler console</span><span>{_e(system_label)}</span><span>Apex policy v4.2</span></div>'
            f'<div class="cc-nav-right">{mode}</div></nav>')


# ---------------------------------------------------------------- hero: headline left, stacked summary cards right
def _verification_line(record: dict) -> str:
    ver = record.get("verification")
    if not ver:
        return "No Evidence Verifier in this system"
    counts = Counter(c.get("label") for c in ver.get("claims") or [])
    parts = [f"{k} {counts[k]}" for k in ("supported", "unsupported", "contradicted", "exempt") if counts.get(k)]
    return " · ".join(parts) or "no claims"


def _hero_cards(record: dict | None, system_label: str, tc: dict | None) -> str:
    if not record:
        return ('<div class="cc-stack cc-stack--single"><div class="cc-ui cc-ui--front">'
                f'{badge("Waiting", True)}<div class="cc-ui-title">Pick a scenario in the sidebar</div>'
                '<div class="cc-ui-row"><span>Replay</span><b>no API calls</b></div>'
                '<div class="cc-ui-row"><span>Live</span><b>needs a key and credit</b></div></div></div>')
    esc, tc = record.get("escalation") or {}, tc or {}
    status = (f'<span class="cc-dot cc-dot--down"></span>Escalate · {_e(esc.get("team") or "no team named")}' if esc.get("flag")
              else '<span class="cc-dot cc-dot--up"></span>Self-service · no rule fired')
    back = ('<div class="cc-ui cc-ui--back">'
            f'{badge("Timing and cost", True)}'
            f'<div class="cc-ui-row"><span>Total</span><b class="cc-mono">{_num(tc.get("total_ms"))} ms</b></div>'
            f'<div class="cc-ui-row"><span>Model calls</span><b class="cc-mono">{_num(tc.get("calls"))}</b></div>'
            f'<div class="cc-ui-row"><span>Cost</span><b class="cc-mono">USD {_num(tc.get("cost_usd"), "{:.5f}")}</b></div></div>')
    front = ('<div class="cc-ui cc-ui--front">'
             f'{badge(system_label, True)}<div class="cc-ui-title">Scenario {_e(record.get("scenario_id"))}</div>'
             f'<div class="cc-ui-status">{status}</div>'
             f'<div class="cc-ui-row"><span>Verification</span><b>{_e(_verification_line(record))}</b></div>'
             f'<div class="cc-ui-row"><span>Rules fired</span><b class="cc-mono">{_e(", ".join(esc.get("rules_fired") or []) or "none")}</b></div></div>')
    return f'<div class="cc-stack">{back}{front}</div>'


def hero(record: dict | None = None, system_label: str = "", tc: dict | None = None) -> str:
    """Dark band: what the console does, jump buttons, and a summary of the chosen scenario."""
    ctas = ('<div class="cc-ctas"><a class="cc-btn cc-btn--primary" href="#draft">Read the draft</a>'
            '<a class="cc-btn cc-btn--outline" href="#decision">Make a decision</a></div>') if record else ""
    return ('<section class="cc-hero"><div class="cc-hero-grid"><div class="cc-hero-copy">'
            f'{badge("Research prototype", True)}<h1 class="cc-display">ClaimCheck handler console</h1>'
            '<p class="cc-lede">Draft replies to motor-claim customers, grounded in the policy, checked for risk and held for '
            'a handler. Replay saved outputs for free, or run a system live.</p>'
            f'{ctas}</div>'
            f'{_hero_cards(record, system_label, tc)}</div></section>')


# ---------------------------------------------------------------- scenario and panels
def scenario_header(scenario_id: str, system_label: str) -> str:
    return (f'<header class="cc-scenario">{badge("Scenario")}'
            f'<h2 class="cc-h2">Scenario {_e(scenario_id)} · {_e(system_label)}</h2></header>')


def customer_message(text: str) -> str:
    return (f'<div class="cc-quote"><div class="cc-quote-head"><span class="cc-plate">“</span>Customer message</div>'
            f'<p>{_e(text)}</p></div>')


def risk_status(esc: dict) -> str:
    """Escalation: an inverted dark card with a red dot; self-service: a soft card with a green dot."""
    if esc.get("flag"):
        return ('<div class="cc-status cc-status--escalate">'
                f'<div class="cc-status-head"><span class="cc-dot cc-dot--down"></span>Escalate · {_e(esc.get("risk_level") or "risk level not set")}</div>'
                f'<div class="cc-status-title">{_e(esc.get("team") or "No team named")}</div>'
                f'<div class="cc-status-meta">Trigger <span class="cc-mono">{_e(esc.get("trigger") or "none")}</span></div></div>')
    return ('<div class="cc-status cc-status--self"><div class="cc-status-head"><span class="cc-dot cc-dot--up"></span>Self-service</div>'
            '<div class="cc-status-title">No escalation rule fired</div></div>')


DECISIONS = {"approve": "Approved", "edit": "Edited, then approved", "escalate": "Escalated", "request_info": "Information requested"}


def decision_status(outcome: dict) -> str:
    """The handler's recorded decision; the full outcome is shown beside it as JSON."""
    action = outcome.get("action")
    title = DECISIONS.get(action, str(action))
    if action == "escalate" and outcome.get("team"):
        title += f" to {outcome['team']}"
    return ('<div class="cc-status cc-status--self"><div class="cc-status-head"><span class="cc-dot cc-dot--up"></span>Decision recorded</div>'
            f'<div class="cc-status-title">{_e(title)}</div>'
            f'<div class="cc-status-meta">{_e(outcome.get("note") or "")}</div></div>')


def _row(plate: str, label: str, value: str, title: str | None = None) -> str:
    tip = f' title="{_e(title)}"' if title else ""
    return (f'<div class="cc-row"{tip}><span class="cc-plate">{_e(plate)}</span><span class="cc-row-label">{_e(label)}</span>'
            f'<span class="cc-row-value cc-mono">{_e(value)}</span></div>')


def stats(tc: dict) -> str:
    """Timing and cost as list rows with numbers in mono, then the time spent in each stage."""
    cost = tc.get("cost_usd")
    rows = [_row("ms", "Total time", f"{_num(tc.get('total_ms'))} ms"),
            _row("#", "Model calls", _num(tc.get("calls"))),
            _row("in", "Tokens in", _num(tc.get("tokens_in"))),
            _row("out", "Tokens out", _num(tc.get("tokens_out"))),
            _row("$", "Cost", f"USD {_num(cost, '{:.5f}')}", None if cost is None else f"USD {cost}")]
    stages = "".join(f'<div class="cc-stage"><span>{_e(k)}</span><span class="cc-mono">{_num(v)} ms</span></div>'
                     for k, v in (tc.get("stages_ms") or {}).items())
    return (f'<div class="cc-rows">{"".join(rows)}</div>'
            + (f'<div class="cc-stages"><div class="cc-stages-head">By stage</div>{stages}</div>' if stages else ""))


# ---------------------------------------------------------------- closing band and footer
FOOTER_COLUMNS = {
    "Systems": ["A: basic RAG", "B v1: ClaimCheck, frozen", "B v2: ClaimCheck v2"],
    "Data": ["Apex Standard Comprehensive Motor Policy v4.2", "Fictional policy, customers and claims", "Replay shows saved outputs only"],
    "Privacy": ["The memory panel shows one customer at a time", "ClaimCheck masks restricted data", "Erase deletes a customer and writes an audit row"],
    "This prototype": ["Runs locally, never deployed", "Replies are never sent", "Not insurance advice"],
}


def footer() -> str:
    cols = "".join(f'<div><div class="cc-foot-head">{_e(h)}</div><ul>{"".join(f"<li>{_e(i)}</li>" for i in items)}</ul></div>'
                   for h, items in FOOTER_COLUMNS.items())
    return ('<section class="cc-band-dark"><h2 class="cc-band-title">Nothing here reaches a customer.</h2>'
            '<p>Every draft waits for a handler’s decision.</p>'
            '<a class="cc-btn cc-btn--outline" href="#top">Back to top</a></section>'
            f'<footer class="cc-footer"><div class="cc-foot-grid">{cols}</div></footer>')
