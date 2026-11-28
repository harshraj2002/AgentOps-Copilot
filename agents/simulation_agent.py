"""
Simulation Agent — Layer 7.
Non-GenAI: rule-based what-if engine that estimates success probability and
operational impact for each candidate recommendation before it's finalized.
Only invoked on the large_llm path (complex/novel incidents) per the routed
graph — cheap incidents skip simulation to save compute.
"""
import time
import random
from storage import db

IMPACT_PROFILE = {
    # AIOps domain
    "restart_cluster": {"downtime_s": 480, "risk_of_recurrence": 0.15},
    "rollback_config": {"downtime_s": 120, "risk_of_recurrence": 0.10},
    "scale_up_resources": {"downtime_s": 0, "risk_of_recurrence": 0.05},
    "failover_database": {"downtime_s": 300, "risk_of_recurrence": 0.25},
    "monitor": {"downtime_s": 0, "risk_of_recurrence": 0.0},

    # CloudOps domain
    "restart_vm_instances": {"downtime_s": 90, "risk_of_recurrence": 0.12},
    "restart_load_balancer": {"downtime_s": 30, "risk_of_recurrence": 0.20},
    "purge_cdn_cache": {"downtime_s": 5, "risk_of_recurrence": 0.08},

    # DataOps domain
    "rerun_dag": {"downtime_s": 600, "risk_of_recurrence": 0.18},
    "rebuild_dbt_models": {"downtime_s": 300, "risk_of_recurrence": 0.15},
    "refresh_warehouse_table": {"downtime_s": 120, "risk_of_recurrence": 0.10},

    # SecOps domain
    "block_source_ip": {"downtime_s": 0, "risk_of_recurrence": 0.20},  # attacker may rotate IPs
    "force_password_reset": {"downtime_s": 60, "risk_of_recurrence": 0.05},

    # MLOps domain
    "trigger_retraining": {"downtime_s": 0, "risk_of_recurrence": 0.15},  # async, doesn't block serving
    "rollback_model_version": {"downtime_s": 45, "risk_of_recurrence": 0.05},

    # FinOps domain
    "terminate_orphaned_resources": {"downtime_s": 0, "risk_of_recurrence": 0.10},
    "enforce_spending_cap": {"downtime_s": 0, "risk_of_recurrence": 0.25},  # may throttle legitimate workloads
}


def run(state: dict) -> dict:
    start = time.time()
    recommendations = state.get("recommendations", [])
    results = []

    for rec in recommendations:
        action = rec.get("action", "monitor")
        profile = IMPACT_PROFILE.get(action, {"downtime_s": 60, "risk_of_recurrence": 0.2})
        # deterministic-ish jitter for demo realism
        success_probability = round(min(rec.get("confidence", 0.5) + random.uniform(-0.05, 0.05), 0.98), 2)
        results.append(
            {
                "action": action,
                "success_probability": success_probability,
                "estimated_downtime_s": profile["downtime_s"],
                "risk_of_recurrence": profile["risk_of_recurrence"],
            }
        )

    state["simulation_results"] = sorted(results, key=lambda r: -r["success_probability"])

    db.log_cost(
        step="simulation_agent",
        model_used="none",
        latency_ms=(time.time() - start) * 1000,
        tokens_estimate=0,
        llm_invoked=False,
    )
    return state
