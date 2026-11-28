"""
Concrete AIOps Domain Adapter — implements the cluster-failure cascade
scenario from the use case document. Other domains (CloudOps, DataOps,
MLOps, FinOps, SecOps) would follow this same pattern.
"""
from adapters.base_adapter import DomainAdapter
from data import simulator


class AIOpsAdapter(DomainAdapter):
    name = "aiops"

    def connect(self) -> list[dict]:
        # In a real deployment this would call Cloud APIs / K8s / Airflow /
        # APM. For the free POC it uses the synthetic event generator.
        return simulator.generate_cluster_failure_scenario()

    @property
    def ontology(self) -> dict:
        return {
            "systems": ["cluster", "etl_pipeline", "database", "dashboard", "iot_gateway"],
            "severities": ["low", "medium", "high"],
        }

    @property
    def policies(self) -> dict:
        # Domain-specific overrides could be merged into config/policies.yaml
        # at load time; empty here means "use global defaults."
        return {}
