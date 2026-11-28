"""
Concrete MLOps Domain Adapter — fifth domain implementation.

Scenario: production model drift triggers automated retraining, but the new
candidate model fails a validation gate in the model registry, leaving the
serving endpoint exposed to degraded prediction quality until resolved.
"""
from adapters.base_adapter import DomainAdapter
from data import simulator


class MLOpsAdapter(DomainAdapter):
    name = "mlops"

    def connect(self) -> list[dict]:
        # In a real deployment this would call MLflow/SageMaker/Vertex AI
        # model monitoring and registry APIs.
        # For the free POC it uses the synthetic event generator.
        return simulator.generate_mlops_scenario()

    @property
    def ontology(self) -> dict:
        return {
            "systems": ["model_monitor", "training_pipeline", "model_registry", "serving_endpoint"],
            "severities": ["low", "medium", "high"],
        }

    @property
    def policies(self) -> dict:
        return {}
