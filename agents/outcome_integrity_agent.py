"""
Outcome Integrity Agent — Layer 9 (NEW).
Cross-checks the top recommendation against real historical success rates
stored in SQLite. If confidence is below threshold, flags the recommendation
for SME review instead of presenting it as certain — this guards against the
LLM sounding confident about something with a weak track record.
"""
import time
from config import settings
from storage import db


def run(state: dict) -> dict:
    start = time.time()
    recommendations = state.get("recommendations", [])

    if not recommendations:
        state["outcome_confidence"] = 0.0
        state["integrity_flag"] = "low_confidence_review"
        return state

    top = recommendations[0]
    action = top.get("action", "monitor")
    # infer an incident_type label from anomalies for history lookup
    systems = sorted({a.get("system") for a in state.get("anomalies", [])})
    incident_type = "_".join(systems) if systems else "unknown"

    historical_success_rate = db.get_success_rate(incident_type, action)
    model_confidence = top.get("confidence", 0.5)

    # blend model confidence with historical evidence (60/40 weighting)
    blended_confidence = round(0.6 * model_confidence + 0.4 * historical_success_rate, 3)

    state["outcome_confidence"] = blended_confidence
    state["integrity_flag"] = (
        "ok" if blended_confidence >= settings.OUTCOME_CONFIDENCE_THRESHOLD else "low_confidence_review"
    )

    db.log_audit(
        agent="outcome_integrity_agent",
        decision=state["integrity_flag"],
        reason=f"Blended confidence {blended_confidence} (model={model_confidence}, "
               f"history={historical_success_rate}) vs threshold {settings.OUTCOME_CONFIDENCE_THRESHOLD}",
        metadata={"action": action, "incident_type": incident_type},
    )
    db.log_cost(
        step="outcome_integrity_agent",
        model_used="none",
        latency_ms=(time.time() - start) * 1000,
        tokens_estimate=0,
        llm_invoked=False,
    )
    return state
