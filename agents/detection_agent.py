"""
Detection Agent (Observer + Behavioral Intelligence Agent) — Layer 2.
Non-GenAI: statistical baseline deviation to flag anomalies.
"""
import time
from storage import db


def run(state: dict) -> dict:
    start = time.time()
    events = state.get("raw_events", [])
    anomalies = []

    for e in events:
        metric = e.get("metric", {})
        is_anomaly = False
        deviation = 0.0

        if "startup_time_s" in metric:
            deviation = metric["startup_time_s"] / max(metric.get("expected_s", 1), 1)
            is_anomaly = deviation >= 2.0
        elif "delay_minutes" in metric:
            deviation = metric["delay_minutes"] / max(metric.get("sla_minutes", 1), 1)
            is_anomaly = deviation >= 1.5
        elif "latency_ms" in metric:
            deviation = metric["latency_ms"] / max(metric.get("baseline_ms", 1), 1)
            is_anomaly = deviation >= 3.0
        elif "staleness_minutes" in metric:
            deviation = metric["staleness_minutes"] / 10
            is_anomaly = deviation >= 2.0

        if is_anomaly or e.get("severity") in ("high", "medium"):
            anomalies.append({**e, "deviation_score": round(deviation, 2)})

    state["anomalies"] = anomalies

    db.log_cost(
        step="detection_agent",
        model_used="none",
        latency_ms=(time.time() - start) * 1000,
        tokens_estimate=0,
        llm_invoked=False,
    )
    return state
