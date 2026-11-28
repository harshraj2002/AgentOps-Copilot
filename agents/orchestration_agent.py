"""
Adaptive Orchestration Agent — Layer 0 (entry node).

Plans WHICH agents should run and in what shape, before the deterministic
pipeline executes. This is the "global" planning layer, distinct from the
Intelligence Router Agent which makes a "local" model-choice decision later.

For this free/local POC the planner is heuristic/rule-based (fully
inspectable and free). It could later be swapped for an LLM-assisted planner
without changing the rest of the graph, since it only writes a plan dict into
state that downstream conditional edges read.
"""
import time
from storage import db


def run(state: dict) -> dict:
    start = time.time()
    events = state.get("raw_events", [])

    systems_involved = {e.get("system") for e in events}
    high_severity_present = any(e.get("severity") == "high" for e in events)
    multi_system = len(systems_involved) > 1

    plan = {
        "run_detection": True,
        "run_correlation": len(events) > 0,
        "parallel_detection_correlation": True,  # independent given raw events; can fan out
        "run_simulation": high_severity_present or multi_system,  # skip sim for trivial single-system blips
        "domain": state.get("domain", "aiops"),
    }

    state["orchestration_plan"] = plan
    state["new_event_arrived"] = False  # reset re-trigger flag each pass

    db.log_audit(
        agent="orchestration_agent",
        decision="plan_created",
        reason=f"{len(events)} event(s) across {len(systems_involved)} system(s); "
               f"high_severity={high_severity_present}, multi_system={multi_system}",
        metadata=plan,
    )
    db.log_cost(
        step="orchestration_agent",
        model_used="none",
        latency_ms=(time.time() - start) * 1000,
        tokens_estimate=0,
        llm_invoked=False,
    )
    return state


def should_run_simulation(state: dict) -> str:
    """Conditional edge used after Recommendation Agent."""
    plan = state.get("orchestration_plan", {})
    return "simulate" if plan.get("run_simulation") else "skip_simulation"
