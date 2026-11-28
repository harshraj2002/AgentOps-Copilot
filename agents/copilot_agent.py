"""
Copilot Interaction Agent — Layer 13.

Handles free-text follow-up questions against the *last analyzed incident*
without re-running the whole LangGraph pipeline. This is a lightweight
keyword router (free, no extra LLM call) — if the question doesn't match a
known intent, it falls back to the full assembled Copilot response from the
Cost Optimization Agent.

This keeps the "ask anything" chat box cheap: most follow-up questions
("what's the risk score?", "why was this escalated?") don't need a fresh
LLM call, only a slightly different view of state that's already been
computed.
"""

_INTENTS = [
    (("root cause", "why did", "why it", "reason"), "root_cause"),
    (("risk", "sla", "breach"), "risk"),
    (("depend", "impact", "blast", "downstream"), "dependency"),
    (("recommend", "action", "fix", "what should"), "recommendation"),
    (("confidence", "integrity", "sure", "certain"), "confidence"),
    (("governance", "approv", "policy", "role"), "governance"),
    (("remediat", "executed", "did it run", "status"), "remediation"),
    (("cost", "llm call", "how many model", "savings"), "cost"),
    (("route", "router", "which model", "small or large"), "routing"),
]


def _match_intent(query: str) -> str:
    q = query.lower()
    for keywords, intent in _INTENTS:
        if any(k in q for k in keywords):
            return intent
    return "full"


def answer(query: str, state: dict) -> str:
    if not state:
        return "No incident has been analyzed yet. Pick a domain and click 'Simulate incident' first."

    intent = _match_intent(query)

    if intent == "root_cause":
        root_cause = state.get("root_cause")
        if root_cause:
            return root_cause
        if state.get("route_decision") == "skip_llm":
            top_action = state.get("recommendations", [{}])[0].get("action", "N/A")
            return (
                "This incident was routed to `skip_llm` (low risk, matched a known pattern), "
                "so no LLM-generated root cause narrative was produced — "
                f"the rule-based recommendation was: {top_action}."
            )
        return "Root cause analysis has not completed for this incident yet."

    if intent == "risk":
        return (
            f"Risk score: **{state.get('risk_score')}**\n\n"
            f"SLA breach probability: **{state.get('sla_breach_probability')}**\n\n"
            f"Blast radius: **{state.get('blast_radius')}** system(s)."
        )

    if intent == "dependency":
        chain = " → ".join(state.get("dependency_chain", []))
        return f"Impacted systems, in order of cascade: **{chain or 'none identified'}**."

    if intent == "recommendation":
        recs = state.get("recommendations", [])
        if not recs:
            return "No recommendations were generated for this incident."
        lines = [f"- **{r.get('action')}** (confidence {r.get('confidence')}): {r.get('expected_outcome')}" for r in recs]
        return "Ranked recommendations:\n\n" + "\n".join(lines)

    if intent == "confidence":
        return (
            f"Outcome confidence: **{state.get('outcome_confidence')}** "
            f"({state.get('integrity_flag')}) — this blends the model's own confidence "
            "with real historical success rates logged in SQLite."
        )

    if intent == "governance":
        return f"Governance decision: **{state.get('governance_decision')}** — {state.get('governance_reason')}"

    if intent == "remediation":
        result = state.get("remediation_result", {})
        return f"Remediation status: **{result.get('status', 'N/A')}** — {result.get('detail', 'No action recorded.')}"

    if intent == "cost":
        summary = state.get("cost_log", [{}])[-1] if state.get("cost_log") else {}
        return (
            f"This session logged **{summary.get('total_steps', 'N/A')}** pipeline steps, "
            f"of which **{summary.get('llm_calls', 'N/A')}** invoked an LLM "
            f"({summary.get('llm_skipped_pct', 'N/A')}% of steps avoided an LLM call entirely)."
        )

    if intent == "routing":
        return f"Routing decision: **{state.get('route_decision')}** — {state.get('route_reason')}"

    # Fallback: full assembled response
    return state.get("copilot_response", "No analysis available.")