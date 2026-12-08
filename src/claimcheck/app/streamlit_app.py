"""ClaimCheck handler console (final brief Phase F). Local only, never deployed.

  uv run streamlit run src/claimcheck/app/streamlit_app.py --server.port 8511

Replay mode (the default) shows saved outputs and needs no API key or credit. Live mode runs a system and needs both.
The look (D74) comes from `.streamlit/config.toml`, `theme.css` and the HTML pieces in `ui.py`; it is presentation only.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

import streamlit as st

from claimcheck.app import review as R
from claimcheck.app import ui
from claimcheck.dataset import splits
from claimcheck.dataset.corpus import load_corpus

st.set_page_config(page_title="ClaimCheck handler console", layout="wide")
st.html(ui.CSS)

CORPUS = load_corpus()
if "tmp" not in st.session_state:
    st.session_state.tmp = Path(tempfile.mkdtemp(prefix="claimcheck_console_"))

# ---------------------------------------------------------------- sidebar: mode, system, input
with st.sidebar:
    st.html(f'{ui.badge("Console")}<div class="cc-side-title">Choose what to review</div>'
            '<p class="cc-side-copy">Replay reads saved outputs and makes no API calls. Live runs a system and is billed.</p>')
    mode = st.radio("Mode", ["Replay saved outputs (no API call)", "Live (needs API key and credit)"], index=0)
    systems = list(R.SYSTEM_LABELS)
    system = st.selectbox("System", systems, index=systems.index(R.default_system()), format_func=R.SYSTEM_LABELS.get,
                          help="The default is the final model chosen by the pre-registered rule (PD14); B v1 until that decision exists.")
    namespace = st.text_input("Customer namespace", value="demo-customer", help="Memory is read and written only inside this namespace.")
    record, scenario = None, None
    if mode.startswith("Replay"):
        folders = [p for p in R.run_folders() if (p / f"outputs_{system}.jsonl").exists()]
        if not folders:
            st.info(f"No saved outputs for {R.SYSTEM_LABELS[system]} yet.")
        else:
            run_dir = st.selectbox("Saved run", folders, format_func=lambda p: p.name)
            recs = R.load_records(run_dir, system)
            if not R.confirm_open():
                st.caption("Confirmation-set records stay hidden until systems-frozen-v2 and prereg-v2 exist (R17).")
            sid = st.selectbox("Scenario", sorted(recs)) if recs else None
            record = recs.get(sid) if sid else None
    else:
        source = st.radio("Input", ["Dev seed or fixture", "Type a message"])
        dev = {s["scenario_id"]: s for s in splits.load_scenarios(splits.DEV_V2 if splits.DEV_V2.exists() else splits.SEEDS)}
        if source.startswith("Dev"):
            scenario = dev[st.selectbox("Scenario", sorted(dev))]
        else:
            msg = st.text_area("Customer message", height=150)
            scenario = {"scenario_id": namespace, "customer_query": msg,
                        "prior_context": {"has_prior_session": False, "session_history_summary": None, "retained_entities": [], "restricted_pii_entities": []}} if msg else None
        if scenario and st.button("Run the system (makes paid API calls)", key="run_live"):
            with st.spinner("Running…"):
                from claimcheck.common.config import load_config
                from claimcheck.systems.base import RunContext
                from claimcheck.systems.registry import build_system
                cfg = load_config()
                sysobj = build_system(system, cfg, st.session_state.tmp)
                st.session_state.live = sysobj.run(scenario, RunContext("console", "live", "console", "console", cfg["models"]["sut"].get("model") or "", False))
        record = st.session_state.get("live")

# ---------------------------------------------------------------- header: nav and dark hero (with a summary of the chosen scenario)
label = R.SYSTEM_LABELS.get(record.get("system"), record.get("system")) if record else R.SYSTEM_LABELS[system]
st.html(ui.nav(not mode.startswith("Replay"), R.SYSTEM_LABELS[system]))
st.html(ui.hero(record, label, R.timing_cost(record) if record else None))

if not record:
    with st.container(key="empty"):
        st.info("Choose a saved run and scenario in the sidebar, or run a system live.")
    st.html(ui.footer())
    st.stop()

# ---------------------------------------------------------------- panels, on the soft grey band
band = st.container(key="band_panels")
with band:
    st.html(ui.scenario_header(record["scenario_id"], label))
    st.html(ui.customer_message(record["input"]["customer_query"]))
    p1, p2 = st.columns([3, 2], gap="large")

with p1:
    with st.container(key="card_reply"):
        st.html(ui.section(1, "Draft", "Draft reply", anchor="draft"))
        st.markdown(record.get("answer") or "")
        with st.expander("Clauses cited or retrieved"):
            for cid, text in R.clauses_for(record, CORPUS).items():
                st.markdown(f"**[{cid}]** {text}")
    with st.container(key="card_verify"):
        st.html(ui.section(3, "Evidence", "Verification"))
        ver = record.get("verification")
        if not ver:
            st.caption("This system has no Evidence Verifier.")
        else:
            st.write(f"Handler review flag: **{'yes' if ver.get('handler_review_flag') else 'no'}** · repairs: {ver.get('revisions', 0)}")
            st.dataframe([{"sentence": c["sentence_index"], "claim": c["text"], "type": c["type"], "label": c["label"],
                           "clause": ", ".join(c.get("clause_ids") or [])} for c in ver.get("claims") or []], use_container_width=True, hide_index=True)
            for s in ver.get("removed_sentences") or []:
                st.markdown(f"- removed: ~~{s}~~")
            for p in ver.get("partially_kept") or []:
                st.markdown(f"- kept only the supported part: {p['kept']}")

with p2:
    with st.container(key="card_risk"):
        st.html(ui.section(2, "Risk", "Escalation"))
        esc = record.get("escalation") or {}
        st.html(ui.risk_status(esc))
        st.write(f"Rules fired: {', '.join(esc.get('rules_fired') or []) or 'none'}")
        if esc.get("rationale"):
            st.caption(esc["rationale"])
        if esc.get("handoff_summary"):
            with st.expander("Handoff summary for the team"):
                st.text(esc["handoff_summary"])
        if (record.get("v2") or {}).get("cap_checks"):
            st.write("Policy limit checks:", record["v2"]["cap_checks"])

    with st.container(key="card_memory"):
        st.html(ui.section(4, "Memory", "What is remembered"))
        mem_path = st.session_state.tmp / f"memory_{record['scenario_id']}_{record.get('system')}.sqlite"
        key = f"mem:{mem_path}"
        if key not in st.session_state:
            st.session_state[key] = R.session_store(record, mem_path)
        mem = st.session_state[key]
        rows = R.memory_rows(mem, record["scenario_id"])
        if rows:
            st.dataframe([{k: r[k] for k in ("type", "label", "value", "status", "source", "confidence")} | {"expires": r["expires_at"] or "life of claim"}
                          for r in rows], use_container_width=True, hide_index=True)
        else:
            st.caption("Nothing stored for this customer.")
        masked = (record.get("memory") or {}).get("masked_items") or []
        if masked:
            st.write("Masked before the model or in the output: " + ", ".join(f"{m['type']} ({m['stage']})" for m in masked))
        if st.button("Erase this customer", type="secondary", key="erase"):
            n = mem.delete_customer(record["scenario_id"])
            st.toast(f"Erased {n} stored items; an 'erased' audit row was written (GEN_COND_4.9).")
            st.rerun()

    with st.container(key="card_timing"):
        st.html(ui.section(5, "Usage", "Timing and cost"))
        st.html(ui.stats(R.timing_cost(record)))

# ---------------------------------------------------------------- handler actions (LangGraph interrupt)
with band, st.container(key="card_decision"):
    st.html(ui.section(6, "Handler", "Handler decision", anchor="decision"))
    gkey = f"graph:{record['scenario_id']}:{record.get('system')}"
    if gkey not in st.session_state:
        graph = R.build_review_graph(lambda s: record, lambda s: R.apply_decision(s, mem))
        cfg = R.new_thread()
        st.session_state[gkey] = (graph, cfg, R.start_review(graph, record["scenario_id"], cfg), None)
    graph, cfg, pending, outcome = st.session_state[gkey]
    if outcome:
        st.html(ui.decision_status(outcome))
        st.json(outcome)
    else:
        action = st.radio("Action", ["approve", "edit", "escalate", "request_info"], horizontal=True,
                          format_func={"approve": "Approve", "edit": "Edit then approve", "escalate": "Escalate", "request_info": "Request information"}.get)
        text, team = None, None
        if action == "edit":
            text = st.text_area("Edited reply", value=record.get("answer_plain") or "", height=160)
        elif action == "request_info":
            text = st.text_input("What to ask the customer for")
        elif action == "escalate":
            team = st.selectbox("Team", R.TEAMS, index=R.TEAMS.index(esc["team"]) if esc.get("team") in R.TEAMS else 0)
        if st.button("Submit decision", type="primary"):
            out = R.resume_review(graph, {"action": action, "text": text, "team": team}, cfg)
            st.session_state[gkey] = (graph, cfg, pending, out)
            st.rerun()

st.html(ui.footer())
