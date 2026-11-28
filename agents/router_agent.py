"""
Intelligence Router Agent (a.k.a. Decision Router / Model Selection Agent) — Layer 5.

This is the mechanism that enforces "selective GenAI use": it inspects
risk score, blast radius, and whether the incident matches a known pattern
in the Memory Agent's knowledge base, then routes to one of:

  skip_llm   -> purely rule-based recommendation, no LLM call
  small_llm  -> fast local Ollama model (e.g. llama3.2:1b)
  large_llm  -> larger local Ollama model (e.g. llama3.1:8b) for novel/complex cases
  escalate   -> flag for human SME review

Implemented as a plain function used both as a graph node (to record the
decision in state) and as the conditional-edge selector in build_graph.py.
"""
import time
from config import settings
from storage import db, vector_store


def _is_known_pattern(anomalies: list[dict]) -> bool:
    if not anomalies:
        return False
    query = " ".join(a.get("message", "") for a in anomalies)
    hits = vector_store.query_knowledge(query, n_results=1)
    if not hits:
        return False
    # crude novelty check via vector distance (lower distance = more similar)
    distance = hits[0].get("distance")
    return distance is not None and distance < 0.35


def decide(state: dict) -> str:
    """Returns the routing key. Used both by run() and as LangGraph's conditional edge fn."""
    risk = state.get("risk_score", 0.0)
    blast_radius = state.get("blast_radius", 0)

    if risk >= settings.RISK_ESCALATE_THRESHOLD:
        return "escalate"

    known = _is_known_pattern(state.get("anomalies", []))

    if risk < settings.RISK_SMALL_LLM_THRESHOLD and known:
        return "skip_llm"

    if risk < settings.RISK_LARGE_LLM_THRESHOLD or (known and blast_radius <= 3):
        return "small_llm"

    return "large_llm"


def run(state: dict) -> dict:
    start = time.time()
    decision = decide(state)

    reasons = {
        "skip_llm": "Low risk & matches known historical pattern — rule-based recommendation is sufficient.",
        "small_llm": "Moderate complexity / limited blast radius — small local model gives fast, adequate explanation.",
        "large_llm": "High complexity, novel pattern, or wide blast radius — large local model needed for reasoning depth.",
        "escalate": "Risk score exceeds escalation threshold — routing to human SME alongside partial analysis.",
    }

    state["route_decision"] = decision
    state["route_reason"] = reasons[decision]

    db.log_audit(
        agent="router_agent",
        decision=decision,
        reason=reasons[decision],
        metadata={"risk_score": state.get("risk_score"), "blast_radius": state.get("blast_radius")},
    )
    db.log_cost(
        step="router_agent",
        model_used="none",
        latency_ms=(time.time() - start) * 1000,
        tokens_estimate=0,
        llm_invoked=False,
    )
    return state
