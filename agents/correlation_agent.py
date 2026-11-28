"""
Correlation / Dependency Intelligence Agent — Layer 3.
Non-GenAI: graph-based dependency modeling (NetworkX).

Supports multiple domain-specific dependency graphs, selected via
state['domain']. Each DomainAdapter's ontology.systems should match the
node names used in its corresponding graph here.
"""
import time
import networkx as nx
from storage import db

# AIOps domain: cluster-failure cascade (from the original use case doc)
_AIOPS_GRAPH = nx.DiGraph()
_AIOPS_GRAPH.add_edges_from(
    [
        ("cluster", "etl_pipeline"),
        ("etl_pipeline", "database"),
        ("database", "dashboard"),
        ("cluster", "iot_gateway"),
        ("iot_gateway", "dashboard"),
    ]
)

# CloudOps domain: VM autoscaling -> load balancer -> CDN / object storage
_CLOUDOPS_GRAPH = nx.DiGraph()
_CLOUDOPS_GRAPH.add_edges_from(
    [
        ("vm_instance", "load_balancer"),
        ("load_balancer", "cdn"),
        ("vm_instance", "object_storage"),
    ]
)

# DataOps domain: Airflow DAG -> dbt job -> data warehouse -> BI dashboard
_DATAOPS_GRAPH = nx.DiGraph()
_DATAOPS_GRAPH.add_edges_from(
    [
        ("airflow_dag", "dbt_job"),
        ("dbt_job", "data_warehouse"),
        ("data_warehouse", "bi_dashboard"),
    ]
)

# SecOps domain: auth service -> SIEM correlation -> WAF -> alert dashboard
_SECOPS_GRAPH = nx.DiGraph()
_SECOPS_GRAPH.add_edges_from(
    [
        ("auth_service", "siem"),
        ("siem", "waf"),
        ("siem", "alert_dashboard"),
    ]
)

# MLOps domain: model monitor -> training pipeline -> model registry -> serving endpoint
_MLOPS_GRAPH = nx.DiGraph()
_MLOPS_GRAPH.add_edges_from(
    [
        ("model_monitor", "training_pipeline"),
        ("training_pipeline", "model_registry"),
        ("model_registry", "serving_endpoint"),
    ]
)

# FinOps domain: cost monitor -> budget alert -> resource inventory -> billing dashboard
_FINOPS_GRAPH = nx.DiGraph()
_FINOPS_GRAPH.add_edges_from(
    [
        ("cost_monitor", "budget_alert"),
        ("budget_alert", "resource_inventory"),
        ("budget_alert", "billing_dashboard"),
    ]
)

DEPENDENCY_GRAPHS = {
    "aiops": _AIOPS_GRAPH,
    "cloudops": _CLOUDOPS_GRAPH,
    "dataops": _DATAOPS_GRAPH,
    "secops": _SECOPS_GRAPH,
    "mlops": _MLOPS_GRAPH,
    "finops": _FINOPS_GRAPH,
}


def run(state: dict) -> dict:
    start = time.time()
    anomalies = state.get("anomalies", [])
    affected_systems = {a["system"] for a in anomalies}

    domain = state.get("domain", "aiops")
    graph = DEPENDENCY_GRAPHS.get(domain, _AIOPS_GRAPH)

    downstream = set()
    for system in affected_systems:
        if system in graph:
            downstream |= nx.descendants(graph, system)

    all_impacted = affected_systems | downstream
    try:
        topo_order = [n for n in nx.topological_sort(graph) if n in all_impacted]
    except nx.NetworkXUnfeasible:
        topo_order = list(all_impacted)

    state["dependency_chain"] = topo_order
    state["blast_radius"] = len(all_impacted)

    db.log_cost(
        step="correlation_agent",
        model_used="none",
        latency_ms=(time.time() - start) * 1000,
        tokens_estimate=0,
        llm_invoked=False,
    )
    return state
