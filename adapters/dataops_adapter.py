"""
Concrete DataOps Domain Adapter — third domain implementation.

Scenario: an Airflow DAG failure (schema drift) cascades into a failed dbt
transformation, a stale data warehouse table, and a BI dashboard freshness
breach.
"""
from adapters.base_adapter import DomainAdapter
from data import simulator


class DataOpsAdapter(DomainAdapter):
    name = "dataops"

    def connect(self) -> list[dict]:
        # In a real deployment this would call Airflow/dbt Cloud APIs and
        # warehouse metadata (e.g. Snowflake/BigQuery table freshness).
        # For the free POC it uses the synthetic event generator.
        return simulator.generate_dataops_scenario()

    @property
    def ontology(self) -> dict:
        return {
            "systems": ["airflow_dag", "dbt_job", "data_warehouse", "bi_dashboard"],
            "severities": ["low", "medium", "high"],
        }

    @property
    def policies(self) -> dict:
        return {}