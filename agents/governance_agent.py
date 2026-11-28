"""
Governance Agent — Layer 8 (NEW).
Reads config/policies.yaml and decides whether the top recommended action
can be auto-approved, needs human approval, or is denied outright — based on
destructiveness, blast radius, and the simulated "active role" for this
session. Every decision is written to the SQLite audit log.
"""
import time
import yaml
from config import settings
from storage import db


def _load_policies() -> dict:
    with open(settings.POLICY_FILE, "r") as f:
        return yaml.safe_load(f)


def run(state: dict) -> dict:
    start = time.time()
    policies = _load_policies()
    recommendations = state.get("recommendations", [])

    if not recommendations:
        state["governance_decision"] = "denied"
        state["governance_reason"] = "No recommendation available to govern."
        return state

    action = recommendations[0].get("action", "monitor")
    blast_radius = state.get("blast_radius", 0)
    active_role = policies.get("session", {}).get("active_role", "sre")

    rule = policies.get("actions", {}).get(action, policies.get("default"))

    reasons = []
    decision = "approved"

    if state.get("integrity_flag") == "low_confidence_review":
        decision = "pending_approval"
        reasons.append("Outcome Integrity Agent flagged low confidence.")

    if active_role not in rule.get("allowed_roles", []):
        decision = "denied"
        reasons.append(f"Role '{active_role}' is not authorized for action '{action}'.")

    if blast_radius > rule.get("max_blast_radius", 3):
        decision = "pending_approval" if decision != "denied" else decision
        reasons.append(f"Blast radius {blast_radius} exceeds auto-approval limit {rule.get('max_blast_radius')}.")

    if decision == "approved" and not rule.get("auto_approve", False):
        decision = "pending_approval"
        reasons.append(f"Action '{action}' is marked destructive/non-auto-approve by policy.")

    if not reasons:
        reasons.append(f"Action '{action}' is within policy limits and auto-approved for role '{active_role}'.")

    state["governance_decision"] = decision
    state["governance_reason"] = " ".join(reasons)

    db.log_audit(
        agent="governance_agent",
        decision=decision,
        reason=state["governance_reason"],
        metadata={"action": action, "blast_radius": blast_radius, "active_role": active_role},
    )
    db.log_cost(
        step="governance_agent",
        model_used="none",
        latency_ms=(time.time() - start) * 1000,
        tokens_estimate=0,
        llm_invoked=False,
    )
    return state
