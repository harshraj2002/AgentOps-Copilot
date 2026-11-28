"""
Streamlit Copilot UI — chat interface + live operational dashboards.

Run with:
    streamlit run ui/app.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
import pandas as pd

from adapters.aiops_adapter import AIOpsAdapter
from adapters.cloudops_adapter import CloudOpsAdapter
from adapters.dataops_adapter import DataOpsAdapter
from adapters.secops_adapter import SecOpsAdapter
from adapters.mlops_adapter import MLOpsAdapter
from adapters.finops_adapter import FinOpsAdapter
from agents import copilot_agent
from graph.build_graph import build_graph
from storage import vector_store, db

st.set_page_config(page_title="AgentOps Copilot", page_icon="🛠️", layout="wide")

vector_store.seed_knowledge_base()

# Domain Adapter registry — add new adapters here as they're implemented.
# The rest of the UI (and the whole LangGraph pipeline) needs no other changes.
ADAPTERS = {
    "AIOps — Cluster failure cascade": AIOpsAdapter,
    "CloudOps — VM/load balancer cascade": CloudOpsAdapter,
    "DataOps — Airflow/dbt pipeline cascade": DataOpsAdapter,
    "SecOps — Brute-force / WAF cascade": SecOpsAdapter,
    "MLOps — Model drift / registry cascade": MLOpsAdapter,
    "FinOps — Cost anomaly / budget cascade": FinOpsAdapter,
}

if "graph_app" not in st.session_state:
    st.session_state.graph_app = build_graph()
if "last_state" not in st.session_state:
    st.session_state.last_state = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

st.title("🛠️ AgentOps Copilot")
st.caption("Intelligent Operations Copilot — free/local stack (Ollama · LangChain · LangGraph)")

tab_chat, tab_dashboard, tab_audit = st.tabs(["💬 Copilot Chat", "📊 Dashboards", "🧾 Governance Audit Trail"])

# ---------------------------------------------------------------------------
# TAB 1 — Copilot Chat
# ---------------------------------------------------------------------------
with tab_chat:
    st.subheader("Simulate an incident and ask the Copilot")

    col1, col2 = st.columns([1, 2])
    with col1:
        domain_label = st.selectbox("Domain", list(ADAPTERS.keys()), key="domain_select")
        adapter_cls = ADAPTERS[domain_label]

        if st.button(f"🚨 Simulate incident ({domain_label.split(' — ')[0]})", use_container_width=True):
            adapter = adapter_cls()
            events = adapter.connect()
            with st.spinner("Running orchestration → detection → correlation → risk → routing → ..."):
                final_state = st.session_state.graph_app.invoke(
                    {"raw_events": events, "domain": adapter.name}
                )
            st.session_state.last_state = final_state
            st.session_state.chat_history.append(
                ("system", f"Simulated {len(events)} events from the {adapter.name} adapter.")
            )
            st.session_state.chat_history.append(("assistant", final_state.get("copilot_response", "")))

    with col2:
        query = st.text_input("Ask the Copilot (e.g. 'What's the risk score?', 'What should I do?', 'Why was this escalated?')")
        if st.button("Send") and query:
            st.session_state.chat_history.append(("user", query))
            answer = copilot_agent.answer(query, st.session_state.last_state)
            st.session_state.chat_history.append(("assistant", answer))

    st.divider()
    for role, msg in st.session_state.chat_history[-20:]:
        with st.chat_message("assistant" if role != "user" else "user"):
            st.markdown(msg)

# ---------------------------------------------------------------------------
# TAB 2 — Dashboards
# ---------------------------------------------------------------------------
with tab_dashboard:
    st.subheader("Operational Intelligence Dashboard")

    summary = db.fetch_cost_summary()
    c1, c2, c3 = st.columns(3)
    c1.metric("Pipeline steps logged", summary["total_steps"])
    c2.metric("LLM calls made", summary["llm_calls"])
    c3.metric("Steps that skipped the LLM", f"{summary['llm_skipped_pct']}%")

    state = st.session_state.last_state
    if state:
        st.markdown(f"### Last incident analysis — domain: `{state.get('domain', 'N/A')}`")
        colA, colB, colC = st.columns(3)
        colA.metric("Risk score", state.get("risk_score", "N/A"))
        colB.metric("Blast radius", state.get("blast_radius", "N/A"))
        colC.metric("Route decision", state.get("route_decision", "N/A"))

        st.markdown("**Dependency chain:** " + " → ".join(state.get("dependency_chain", [])))

        if state.get("simulation_results"):
            st.markdown("### Simulation Agent — corrective action comparison")
            st.dataframe(pd.DataFrame(state["simulation_results"]), use_container_width=True)

        if state.get("recommendations"):
            st.markdown("### Recommendation Agent — ranked actions")
            st.dataframe(pd.DataFrame(state["recommendations"]), use_container_width=True)

        st.markdown("### Outcome Integrity & Governance")
        colD, colE = st.columns(2)
        colD.info(f"Outcome confidence: {state.get('outcome_confidence')} ({state.get('integrity_flag')})")
        colE.warning(f"Governance: {state.get('governance_decision')} — {state.get('governance_reason')}")
    else:
        st.info("Simulate an incident in the Copilot Chat tab to populate this dashboard.")

# ---------------------------------------------------------------------------
# TAB 3 — Governance Audit Trail
# ---------------------------------------------------------------------------
with tab_audit:
    st.subheader("Full audit trail (SQLite-backed)")
    rows = db.fetch_audit_log(limit=100)
    if rows:
        df = pd.DataFrame(rows, columns=["timestamp", "agent", "decision", "reason", "metadata"])
        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="s")
        st.dataframe(df, use_container_width=True)
    else:
        st.info("No audit entries yet — simulate an incident first.")
