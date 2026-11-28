"""
Recommendation Agent — Layer 6.
When GenAI is in the loop, uses the LLM to rank/summarize corrective actions
with confidence scores. When routed to skip_llm, falls back to a pure
rule-based lookup keyed on the anomaly system.
"""
import json
import time
import re
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from config import settings
from storage import db

RULE_BASED_ACTIONS = {
    # AIOps domain
    "cluster": {"action": "restart_cluster", "confidence": 0.8, "expected_outcome": "Cluster restarts with corrected image; downstream systems recover within ~10 min."},
    "etl_pipeline": {"action": "rollback_config", "confidence": 0.7, "expected_outcome": "Pipeline reverts to last known-good config; delay clears next scheduled run."},
    "iot_gateway": {"action": "scale_up_resources", "confidence": 0.75, "expected_outcome": "Additional ingestion capacity clears the sensor backlog."},
    "dashboard": {"action": "failover_database", "confidence": 0.5, "expected_outcome": "Failover restores fresh data flow; monitor for cascade risk."},

    # CloudOps domain
    "vm_instance": {"action": "restart_vm_instances", "confidence": 0.8, "expected_outcome": "Unhealthy instances are recycled; autoscaling group returns to full capacity within ~5 min."},
    "load_balancer": {"action": "restart_load_balancer", "confidence": 0.65, "expected_outcome": "Load balancer health checks reset; error rate returns to baseline once instances recover."},
    "cdn": {"action": "purge_cdn_cache", "confidence": 0.7, "expected_outcome": "Edge caches purged and repopulated from a healthy origin, clearing stale content."},
    "object_storage": {"action": "scale_up_resources", "confidence": 0.6, "expected_outcome": "Additional storage throughput reduces read latency for backup/log writes."},

    # DataOps domain
    "airflow_dag": {"action": "rerun_dag", "confidence": 0.75, "expected_outcome": "DAG re-run after schema-drift fix clears the extract failure and unblocks downstream tasks."},
    "dbt_job": {"action": "rebuild_dbt_models", "confidence": 0.7, "expected_outcome": "Affected dbt models rebuild once upstream source data is available again."},
    "data_warehouse": {"action": "refresh_warehouse_table", "confidence": 0.65, "expected_outcome": "Forced table refresh clears staleness once upstream jobs succeed."},
    "bi_dashboard": {"action": "monitor", "confidence": 0.6, "expected_outcome": "Dashboard freshness resolves automatically once warehouse table is refreshed."},

    # SecOps domain
    "auth_service": {"action": "block_source_ip", "confidence": 0.85, "expected_outcome": "Blocking the offending IP range halts further brute-force attempts immediately."},
    "siem": {"action": "force_password_reset", "confidence": 0.7, "expected_outcome": "Forcing a reset for the targeted account neutralizes any credentials that may have been compromised."},
    "waf": {"action": "block_source_ip", "confidence": 0.75, "expected_outcome": "WAF-level IP block stops the request flood at the edge, reducing load on downstream services."},
    "alert_dashboard": {"action": "monitor", "confidence": 0.6, "expected_outcome": "Alert queue drains automatically once the source IP is blocked."},

    # MLOps domain
    "model_monitor": {"action": "trigger_retraining", "confidence": 0.75, "expected_outcome": "Kicking off retraining on fresh data addresses the underlying drift."},
    "training_pipeline": {"action": "monitor", "confidence": 0.6, "expected_outcome": "Retraining is already in progress; no additional action needed yet."},
    "model_registry": {"action": "rollback_model_version", "confidence": 0.8, "expected_outcome": "Reverting to the last validated champion model avoids serving a regressed candidate."},
    "serving_endpoint": {"action": "rollback_model_version", "confidence": 0.7, "expected_outcome": "Serving the last known-good model version restores prediction quality immediately."},

    # FinOps domain
    "cost_monitor": {"action": "terminate_orphaned_resources", "confidence": 0.75, "expected_outcome": "Removing idle resources directly reduces the anomalous spend."},
    "budget_alert": {"action": "enforce_spending_cap", "confidence": 0.65, "expected_outcome": "A temporary spending cap prevents further budget overage while the root cause is investigated."},
    "resource_inventory": {"action": "terminate_orphaned_resources", "confidence": 0.85, "expected_outcome": "Terminating the 14 idle GPU instances stops ongoing waste immediately."},
    "billing_dashboard": {"action": "monitor", "confidence": 0.6, "expected_outcome": "Dashboard risk flag clears once spend normalizes after cleanup."},
}

PROMPT = ChatPromptTemplate.from_template(
    """Given this root cause and retrieved historical knowledge, propose 1-3
ranked corrective actions. Only choose from this action set:
restart_cluster, rollback_config, scale_up_resources, failover_database,
restart_vm_instances, restart_load_balancer, purge_cdn_cache,
rerun_dag, rebuild_dbt_models, refresh_warehouse_table,
block_source_ip, force_password_reset,
trigger_retraining, rollback_model_version,
terminate_orphaned_resources, enforce_spending_cap, monitor.

Root cause:
{root_cause}

Historical knowledge:
{knowledge}

Respond ONLY with a JSON array, no markdown, no preamble, in this exact shape:
[{{"action": "...", "confidence": 0.0-1.0, "expected_outcome": "..."}}]"""
)


def _rule_based(state: dict) -> list[dict]:
    systems = {a.get("system") for a in state.get("anomalies", [])}
    recs = [RULE_BASED_ACTIONS[s] for s in systems if s in RULE_BASED_ACTIONS]
    if not recs:
        recs = [{"action": "monitor", "confidence": 0.9, "expected_outcome": "No corrective action needed; continue monitoring."}]
    return sorted(recs, key=lambda r: -r["confidence"])


def _extract_json_array(text: str):
    match = re.search(r"\[.*\]", text, re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


def run(state: dict) -> dict:
    start = time.time()
    route = state.get("route_decision", "skip_llm")

    if route == "skip_llm":
        state["recommendations"] = _rule_based(state)
        db.log_cost(step="recommendation_agent", model_used="none",
                    latency_ms=(time.time() - start) * 1000, tokens_estimate=0, llm_invoked=False)
        return state

    model_name = settings.OLLAMA_LARGE_MODEL if route == "large_llm" else settings.OLLAMA_SMALL_MODEL
    llm = ChatOllama(model=model_name, base_url=settings.OLLAMA_BASE_URL, temperature=0.2)
    chain = PROMPT | llm

    knowledge_text = "\n".join(
        f"- {k['text']} (past action: {k['metadata'].get('action')}, success: {k['metadata'].get('success')})"
        for k in state.get("retrieved_knowledge", [])
    ) or "No closely matching historical incidents."

    response = chain.invoke({"root_cause": state.get("root_cause", ""), "knowledge": knowledge_text})
    text = response.content if hasattr(response, "content") else str(response)

    parsed = _extract_json_array(text)
    state["recommendations"] = parsed if parsed else _rule_based(state)

    tokens_estimate = int((len(knowledge_text) + len(text)) / 4)
    db.log_cost(
        step="recommendation_agent",
        model_used=model_name,
        latency_ms=(time.time() - start) * 1000,
        tokens_estimate=tokens_estimate,
        llm_invoked=True,
    )
    return state
