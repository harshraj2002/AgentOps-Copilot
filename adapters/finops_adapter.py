"""
Concrete FinOps Domain Adapter — sixth domain implementation.

Scenario: a cloud spend anomaly breaches a project's monthly budget
threshold; investigation traces the root cause to orphaned/idle resources,
surfaced as a billing risk alert on the CXO cost dashboard.
"""
from adapters.base_adapter import DomainAdapter
from data import simulator


class FinOpsAdapter(DomainAdapter):
    name = "finops"

    def connect(self) -> list[dict]:
        # In a real deployment this would call cloud billing export APIs
        # (AWS Cost Explorer, GCP Billing, Azure Cost Management).
        # For the free POC it uses the synthetic event generator.
        return simulator.generate_finops_scenario()

    @property
    def ontology(self) -> dict:
        return {
            "systems": ["cost_monitor", "budget_alert", "resource_inventory", "billing_dashboard"],
            "severities": ["low", "medium", "high"],
        }

    @property
    def policies(self) -> dict:
        return {}
