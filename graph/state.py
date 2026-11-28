"""
Shared state passed between every node in the LangGraph StateGraph.
Every agent reads what it needs and writes back its outputs.
"""
from typing import TypedDict, List, Dict, Any, Optional


class OpsState(TypedDict, total=False):
    # --- Raw input ---
    raw_events: List[Dict[str, Any]]          # synthetic events from simulator
    domain: str                                 # e.g. "aiops"
    user_query: Optional[str]                   # Copilot chat query, if any

    # --- Orchestration Agent (Layer 0) ---
    orchestration_plan: Dict[str, Any]           # which agents to run, parallel flags
    new_event_arrived: bool

    # --- Detection Agent (Layer 2) ---
    anomalies: List[Dict[str, Any]]

    # --- Correlation Agent (Layer 3) ---
    dependency_chain: List[str]
    blast_radius: int

    # --- Risk Agent (Layer 4) ---
    risk_score: float
    sla_breach_probability: float

    # --- Router Agent (Layer 5) ---
    route_decision: str                          # skip_llm | small_llm | large_llm | escalate
    route_reason: str

    # --- RCA Agent (Layer 6) ---
    root_cause: str
    root_cause_evidence: List[str]

    # --- Memory Agent (Layer 6 / RAG) ---
    retrieved_knowledge: List[Dict[str, Any]]

    # --- Recommendation Agent (Layer 6) ---
    recommendations: List[Dict[str, Any]]        # [{action, confidence, expected_outcome}]

    # --- Simulation Agent (Layer 7) ---
    simulation_results: List[Dict[str, Any]]

    # --- Outcome Integrity Agent (Layer 9) ---
    outcome_confidence: float
    integrity_flag: str                          # "ok" | "low_confidence_review"

    # --- Governance Agent (Layer 8) ---
    governance_decision: str                      # approved | denied | pending_approval
    governance_reason: str

    # --- Remediation Agent (Layer 10) ---
    remediation_result: Dict[str, Any]

    # --- Cost Optimization Agent (Layer 11) ---
    cost_log: List[Dict[str, Any]]

    # --- Copilot response ---
    copilot_response: str
