"""Handler console presentation (D74), offline: record text is escaped before it goes into custom HTML,
numbers are shown as recorded, the hero summarises the chosen record, and the theme files exist with the
tokens the page relies on."""
import tomllib

from claimcheck.app import ui
from claimcheck.paths import ROOT

HOSTILE = '<img src=x onerror="alert(1)"> & "quotes"'
TC = {"total_ms": 28270, "calls": 9, "tokens_in": 8549, "tokens_out": 8752, "cost_usd": 0.006302,
      "stages_ms": {"retrieve": 3, "verify": 21127}}
REC = {"scenario_id": "CLM_SCN_004", "escalation": {"flag": True, "team": "Technical Claims Team", "trigger": "POLICY_EXCLUSION",
                                                    "risk_level": "HIGH_IMMEDIATE", "rules_fired": ["R5"]},
       "verification": {"claims": [{"label": "supported"}, {"label": "supported"}, {"label": "unsupported"}]}}


def test_record_text_is_escaped_in_every_html_piece():
    hostile_rec = {"scenario_id": HOSTILE, "escalation": {"flag": True, "team": HOSTILE, "rules_fired": [HOSTILE]},
                   "verification": {"claims": [{"label": HOSTILE}]}}
    pieces = [ui.customer_message(HOSTILE), ui.scenario_header(HOSTILE, HOSTILE), ui.nav(False, HOSTILE),
              ui.risk_status({"flag": True, "team": HOSTILE, "trigger": HOSTILE, "risk_level": HOSTILE}),
              ui.decision_status({"action": "escalate", "team": HOSTILE, "note": HOSTILE}),
              ui.stats({"stages_ms": {HOSTILE: 5}}), ui.section(1, HOSTILE, HOSTILE, anchor=HOSTILE), ui.badge(HOSTILE),
              ui.hero(hostile_rec, HOSTILE, {"total_ms": 1})]
    for html in pieces:
        assert "<img" not in html and 'onerror="' not in html
        assert "&lt;img" in html and "&amp;" in html


def test_hero_and_footer_render_without_disclaimer_lines():
    for html in (ui.hero(), ui.hero(REC, "B v1 (frozen)", TC), ui.footer()):
        assert ui.DISCLAIMER not in html
        assert "ClaimCheck · MSc research prototype" not in html
    assert "ClaimCheck handler console" in ui.hero()


def test_hero_summarises_the_chosen_record_and_links_to_its_panels():
    html = ui.hero(REC, "B v1 (frozen)", TC)
    for s in ("Scenario CLM_SCN_004", "B v1 (frozen)", "Escalate · Technical Claims Team", "supported 2 · unsupported 1",
              ">R5<", "28,270 ms", "USD 0.00630", 'href="#draft"', 'href="#decision"'):
        assert s in html, s
    assert "No Evidence Verifier" in ui.hero({"scenario_id": "X", "escalation": {"flag": False}}, "A (basic RAG)", {})
    assert "Self-service" in ui.hero({"scenario_id": "X", "escalation": {"flag": False}}, "A (basic RAG)", {})
    empty = ui.hero()
    assert "Pick a scenario" in empty and 'href="#' not in empty   # no jump buttons when there is nothing to jump to
    assert 'id="draft"' in ui.section(1, "Draft", "Draft reply", anchor="draft")


def test_risk_status_shows_every_escalation_field_or_self_service():
    esc = ui.risk_status({"flag": True, "team": "Technical Claims Team", "trigger": "POLICY_EXCLUSION", "risk_level": "HIGH_IMMEDIATE"})
    assert "cc-status--escalate" in esc and all(s in esc for s in ("Technical Claims Team", "POLICY_EXCLUSION", "HIGH_IMMEDIATE"))
    selfs = ui.risk_status({"flag": False})
    assert "cc-status--self" in selfs and "No escalation rule fired" in selfs


def test_stats_show_recorded_values_and_mark_missing_ones():
    html = ui.stats(TC)
    for s in ("28,270 ms", ">9<", "8,549", "8,752", "USD 0.00630", 'title="USD 0.006302"', "verify", "21,127 ms", "3 ms"):
        assert s in html, s
    empty = ui.stats({})
    assert empty.count("—") == 5 and "cc-stages" not in empty and "title=" not in empty


def test_decision_labels_and_scenario_heading_text():
    assert "Escalated to Technical Claims Team" in ui.decision_status({"action": "escalate", "team": "Technical Claims Team"})
    assert "Edited, then approved" in ui.decision_status({"action": "edit"})
    head = ui.scenario_header("CLM_SCN_002", "B v1 (frozen)")
    assert "Scenario CLM_SCN_002 · B v1 (frozen)" in head          # the screenshot script finds "Scenario <id>"
    assert ">Handler decision<" in ui.section(6, "Handler", "Handler decision")


def test_theme_files_exist_and_agree_on_the_core_tokens():
    cfg = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))["theme"]
    assert cfg["base"] == "light" and cfg["backgroundColor"] == "#FFFFFF" and cfg["primaryColor"] == "#0052FF"
    css = ui.css()
    assert css.startswith("<style>") and "--cc-primary: #0052FF" in css and "--cc-canvas: #FFFFFF" in css
    assert "<svg" not in css   # st.html sanitises inline SVG away, so the theme never relies on it
