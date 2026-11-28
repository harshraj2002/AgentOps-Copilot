"""
Concrete CloudOps Domain Adapter — second domain implementation, proving the
Domain Adapter Layer is pluggable without touching core agents.

Scenario: VM autoscaling group degradation cascades into load balancer
health-check failures, CDN staleness, and object storage latency.
"""
from adapters.base_adapter import DomainAdapter
from data import simulator


class CloudOpsAdapter(DomainAdapter):
    name = "cloudops"

    def connect(self) -> list[dict]:
        # In a real deployment this would call cloud provider APIs
        # (AWS/GCP/Azure autoscaling, load balancer, CDN, storage metrics).
        # For the free POC it uses the synthetic event generator.
        return simulator.generate_cloudops_scenario()

    @property
    def ontology(self) -> dict:
        return {
            "systems": ["vm_instance", "load_balancer", "cdn", "object_storage"],
            "severities": ["low", "medium", "high"],
        }

    @property
    def policies(self) -> dict:
        # Domain-specific overrides could be merged into config/policies.yaml
        # at load time; empty here means "use global defaults."
        return {}