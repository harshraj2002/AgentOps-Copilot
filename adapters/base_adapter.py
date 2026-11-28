"""
Domain Adapter Layer — thin, pluggable interface.

Each domain (AIOps, CloudOps, DataOps, MLOps, FinOps, SecOps) implements this
interface so the core agents stay domain-agnostic. Only AIOps is implemented
for this free POC; the others can be added later without touching agents/.
"""
from abc import ABC, abstractmethod


class DomainAdapter(ABC):
    """Every domain adapter must implement connect(), ontology, and policies."""

    name: str = "base"

    @abstractmethod
    def connect(self) -> list[dict]:
        """Fetch/generate raw events for this domain. Returns a list of event dicts."""
        raise NotImplementedError

    @property
    @abstractmethod
    def ontology(self) -> dict:
        """Domain-specific vocabulary: systems, severities, metric definitions."""
        raise NotImplementedError

    @property
    @abstractmethod
    def policies(self) -> dict:
        """Domain-specific governance overrides (merged with global policies.yaml)."""
        raise NotImplementedError
