"""
Concrete SecOps Domain Adapter — fourth domain implementation.

Scenario: a brute-force credential-stuffing campaign trips SIEM correlation
rules, triggers WAF rate-limiting, and risks cascading into a growing
security alert queue if not contained quickly.
"""
from adapters.base_adapter import DomainAdapter
from data import simulator


class SecOpsAdapter(DomainAdapter):
    name = "secops"

    def connect(self) -> list[dict]:
        # In a real deployment this would call SIEM/EDR APIs (e.g. Splunk,
        # Sentinel, CrowdStrike) and WAF/CDN security event feeds.
        # For the free POC it uses the synthetic event generator.
        return simulator.generate_secops_scenario()

    @property
    def ontology(self) -> dict:
        return {
            "systems": ["auth_service", "siem", "waf", "alert_dashboard"],
            "severities": ["low", "medium", "high"],
        }

    @property
    def policies(self) -> dict:
        return {}