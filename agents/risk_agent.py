"""
Risk Prediction Agent — Layer 4.
Non-GenAI: rule-weighted scoring from anomaly severity + blast radius.
(A real deployment would swap this for a trained sklearn classifier over
historical incident data; the weighted formula here is a transparent stand-in.)
"""
import time
from storage import db

SEVERITY_WEIGHT = {"low": 0.15, "medium": 0.45, "high": 0.8}


def run(state: dict) -> dict:
    start = time.time()
    anomalies = state.get("anomalies", [])
    blast_radius = state.get("blast_radius", 0)

    if not anomalies:
        risk_score = 0.05
    else:
        severity_component = max(SEVERITY_WEIGHT.get(a.get("severity", "low"), 0.15) for a in anomalies)
        deviation_component = min(sum(a.get("deviation_score", 0) for a in anomalies) / (10 * len(anomalies)), 1.0)
        blast_component = min(blast_radius / 5, 1.0)
        risk_score = round(0.5 * severity_component + 0.25 * deviation_component + 0.25 * blast_component, 3)

    state["risk_score"] = risk_score
    state["sla_breach_probability"] = round(min(risk_score * 1.1, 1.0), 3)

    db.log_cost(
        step="risk_agent",
        model_used="none",
        latency_ms=(time.time() - start) * 1000,
        tokens_estimate=0,
        llm_invoked=False,
    )
    return state
