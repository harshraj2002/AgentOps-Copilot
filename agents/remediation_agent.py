"""
Remediation / Action Agent — Layer 10 (NEW, simulated).
Only fires if the Governance Agent approved the action. Does NOT touch real
infrastructure — these are stub functions that log a simulated action and
outcome, so the project can demonstrate a full closed loop safely and for free.
"""
import time
import random
from storage import db


def restart_cluster(context: dict) -> dict:
    time.sleep(0.05)
    return {"action": "restart_cluster", "status": "success", "detail": "Simulated cluster restart with corrected image tag."}


def rollback_config(context: dict) -> dict:
    time.sleep(0.05)
    return {"action": "rollback_config", "status": "success", "detail": "Simulated config rollback to last known-good version."}


def scale_up_resources(context: dict) -> dict:
    time.sleep(0.05)
    return {"action": "scale_up_resources", "status": "success", "detail": "Simulated ingestion capacity scale-up."}


def failover_database(context: dict) -> dict:
    time.sleep(0.05)
    # deliberately modeled as less reliable, matching historical knowledge base
    success = random.random() > 0.3
    return {
        "action": "failover_database",
        "status": "success" if success else "partial_failure",
        "detail": "Simulated database failover." if success else "Simulated failover triggered a secondary cascade; manual review needed.",
    }


def restart_vm_instances(context: dict) -> dict:
    time.sleep(0.05)
    return {"action": "restart_vm_instances", "status": "success", "detail": "Simulated recycle of unhealthy instances in the autoscaling group."}


def restart_load_balancer(context: dict) -> dict:
    time.sleep(0.05)
    return {"action": "restart_load_balancer", "status": "success", "detail": "Simulated load balancer health-check reset."}


def purge_cdn_cache(context: dict) -> dict:
    time.sleep(0.05)
    return {"action": "purge_cdn_cache", "status": "success", "detail": "Simulated CDN edge cache purge and repopulation from origin."}


def rerun_dag(context: dict) -> dict:
    time.sleep(0.05)
    return {"action": "rerun_dag", "status": "success", "detail": "Simulated Airflow DAG re-run after schema-drift fix."}


def rebuild_dbt_models(context: dict) -> dict:
    time.sleep(0.05)
    return {"action": "rebuild_dbt_models", "status": "success", "detail": "Simulated rebuild of affected dbt models."}


def refresh_warehouse_table(context: dict) -> dict:
    time.sleep(0.05)
    return {"action": "refresh_warehouse_table", "status": "success", "detail": "Simulated forced refresh of the stale warehouse table."}


def block_source_ip(context: dict) -> dict:
    time.sleep(0.05)
    return {"action": "block_source_ip", "status": "success", "detail": "Simulated firewall/WAF rule blocking the offending source IP range."}


def force_password_reset(context: dict) -> dict:
    time.sleep(0.05)
    return {"action": "force_password_reset", "status": "success", "detail": "Simulated forced password reset + session invalidation for the targeted account."}


def trigger_retraining(context: dict) -> dict:
    time.sleep(0.05)
    return {"action": "trigger_retraining", "status": "success", "detail": "Simulated retraining job started on the latest labeled dataset."}


def rollback_model_version(context: dict) -> dict:
    time.sleep(0.05)
    return {"action": "rollback_model_version", "status": "success", "detail": "Simulated rollback of the serving endpoint to the last validated champion model."}


def terminate_orphaned_resources(context: dict) -> dict:
    time.sleep(0.05)
    return {"action": "terminate_orphaned_resources", "status": "success", "detail": "Simulated termination of 14 idle GPU instances, halting further waste."}


def enforce_spending_cap(context: dict) -> dict:
    time.sleep(0.05)
    return {"action": "enforce_spending_cap", "status": "success", "detail": "Simulated temporary spending cap applied to the project's billing account."}


def monitor(context: dict) -> dict:
    return {"action": "monitor", "status": "success", "detail": "No action taken; continuing to monitor."}


ACTION_MAP = {
    "restart_cluster": restart_cluster,
    "rollback_config": rollback_config,
    "scale_up_resources": scale_up_resources,
    "failover_database": failover_database,
    "restart_vm_instances": restart_vm_instances,
    "restart_load_balancer": restart_load_balancer,
    "purge_cdn_cache": purge_cdn_cache,
    "rerun_dag": rerun_dag,
    "rebuild_dbt_models": rebuild_dbt_models,
    "refresh_warehouse_table": refresh_warehouse_table,
    "block_source_ip": block_source_ip,
    "force_password_reset": force_password_reset,
    "trigger_retraining": trigger_retraining,
    "rollback_model_version": rollback_model_version,
    "terminate_orphaned_resources": terminate_orphaned_resources,
    "enforce_spending_cap": enforce_spending_cap,
    "monitor": monitor,
}


def run(state: dict) -> dict:
    start = time.time()
    decision = state.get("governance_decision")
    recommendations = state.get("recommendations", [])
    action = recommendations[0].get("action", "monitor") if recommendations else "monitor"

    systems = sorted({a.get("system") for a in state.get("anomalies", [])})
    incident_type = "_".join(systems) if systems else "unknown"

    if decision != "approved":
        result = {
            "action": action,
            "status": "not_executed",
            "detail": f"Held for governance reason: {state.get('governance_reason')}",
        }
        state["remediation_result"] = result
        db.log_cost(step="remediation_agent", model_used="none",
                    latency_ms=(time.time() - start) * 1000, tokens_estimate=0, llm_invoked=False)
        return state

    executor = ACTION_MAP.get(action, monitor)
    result = executor({"state": state})
    state["remediation_result"] = result

    db.log_outcome(
        incident_type=incident_type,
        action_taken=action,
        success=(result["status"] == "success"),
        notes=result["detail"],
    )
    db.log_audit(
        agent="remediation_agent",
        decision=result["status"],
        reason=result["detail"],
        metadata={"action": action},
    )
    db.log_cost(
        step="remediation_agent",
        model_used="none",
        latency_ms=(time.time() - start) * 1000,
        tokens_estimate=0,
        llm_invoked=False,
    )
    return state
