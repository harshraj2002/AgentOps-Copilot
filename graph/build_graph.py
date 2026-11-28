"""
Builds the full LangGraph StateGraph, wiring together every agent.

Flow:

  orchestration
      -> detection
      -> correlation
      -> risk
      -> router                       (records decision)
          -> (conditional: route_decision)
              skip_llm   -> recommendation
              small_llm  -> rca -> memory -> recommendation
              large_llm  -> rca -> memory -> recommendation
              escalate   -> escalate_node -> cost_optimization (end)
      -> (conditional: orchestration_plan.run_simulation)
          simulate       -> simulation -> outcome_integrity
          skip_simulation-> outcome_integrity
      -> outcome_integrity
      -> governance
      -> remediation
      -> cost_optimization
      -> END
"""
from langgraph.graph import StateGraph, END
from graph.state import OpsState
from agents import (
    orchestration_agent,
    detection_agent,
    correlation_agent,
    risk_agent,
    router_agent,
    rca_agent,
    memory_agent,
    recommendation_agent,
    simulation_agent,
    outcome_integrity_agent,
    governance_agent,
    remediation_agent,
    cost_optimization_agent,
)
from storage import db


def _escalate_node(state: dict) -> dict:
    state["copilot_response"] = (
        "⚠️ This incident has been escalated to a human SME.\n\n"
        f"Risk score: {state.get('risk_score')}\n"
        f"Impacted systems: {' -> '.join(state.get('dependency_chain', []))}\n"
        f"Reason: {state.get('route_reason')}"
    )
    db.log_audit(agent="escalation", decision="escalated", reason=state.get("route_reason", ""))
    return state


def build_graph():
    graph = StateGraph(OpsState)

    # Register nodes
    graph.add_node("orchestration", orchestration_agent.run)
    graph.add_node("detection", detection_agent.run)
    graph.add_node("correlation", correlation_agent.run)
    graph.add_node("risk", risk_agent.run)
    graph.add_node("router", router_agent.run)
    graph.add_node("rca", rca_agent.run)
    graph.add_node("memory", memory_agent.run)
    graph.add_node("recommendation", recommendation_agent.run)
    graph.add_node("simulation", simulation_agent.run)
    graph.add_node("outcome_integrity", outcome_integrity_agent.run)
    graph.add_node("governance", governance_agent.run)
    graph.add_node("remediation", remediation_agent.run)
    graph.add_node("cost_optimization", cost_optimization_agent.run)
    graph.add_node("escalate_node", _escalate_node)

    graph.set_entry_point("orchestration")

    graph.add_edge("orchestration", "detection")
    graph.add_edge("detection", "correlation")
    graph.add_edge("correlation", "risk")
    graph.add_edge("risk", "router")

    # Intelligence Router Agent conditional branch
    graph.add_conditional_edges(
        "router",
        router_agent.decide,
        {
            "skip_llm": "recommendation",
            "small_llm": "rca",
            "large_llm": "rca",
            "escalate": "escalate_node",
        },
    )
    graph.add_edge("rca", "memory")
    graph.add_edge("memory", "recommendation")
    graph.add_edge("escalate_node", "cost_optimization")

    # Orchestration Agent decides whether Simulation Agent runs at all
    graph.add_conditional_edges(
        "recommendation",
        orchestration_agent.should_run_simulation,
        {
            "simulate": "simulation",
            "skip_simulation": "outcome_integrity",
        },
    )
    graph.add_edge("simulation", "outcome_integrity")
    graph.add_edge("outcome_integrity", "governance")
    graph.add_edge("governance", "remediation")
    graph.add_edge("remediation", "cost_optimization")
    graph.add_edge("cost_optimization", END)

    return graph.compile()
