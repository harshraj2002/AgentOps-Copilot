"""
Cost Optimization Agent — Layer 11.
Analyzes the cost_log entries written throughout this run, computes the
selective-GenAI-use savings, and also assembles the final Copilot-facing
response (root cause + impact + risk + recommendation + governance status).
"""
import time
from storage import db


def run(state: dict) -> dict:
    start = time.time()
    summary = db.fetch_cost_summary()
    state["cost_log"] = state.get("cost_log", []) + [summary]

    recs = state.get("recommendations", [])
    top_rec = recs[0] if recs else {"action": "monitor", "expected_outcome": "N/A"}

    response_parts = [
        f"**Root cause:** {state.get('root_cause', 'Not analyzed (skip_llm path).')}",
        f"**Impacted systems:** {' -> '.join(state.get('dependency_chain', [])) or 'None'}",
        f"**Risk score:** {state.get('risk_score', 0)} (SLA breach probability: {state.get('sla_breach_probability', 0)})",
        f"**Routing decision:** {state.get('route_decision')} — {state.get('route_reason')}",
        f"**Top recommendation:** {top_rec.get('action')} — {top_rec.get('expected_outcome')}",
        f"**Outcome confidence:** {state.get('outcome_confidence', 'N/A')} ({state.get('integrity_flag', 'N/A')})",
        f"**Governance:** {state.get('governance_decision')} — {state.get('governance_reason')}",
        f"**Remediation:** {state.get('remediation_result', {}).get('detail', 'Not executed.')}",
        f"**Cost note:** {summary['llm_skipped_pct']}% of pipeline steps across this session avoided an LLM call.",
    ]
    state["copilot_response"] = "\n\n".join(response_parts)

    db.log_cost(
        step="cost_optimization_agent",
        model_used="none",
        latency_ms=(time.time() - start) * 1000,
        tokens_estimate=0,
        llm_invoked=False,
    )
    return state
