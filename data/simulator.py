"""
Synthetic enterprise event generator (Faker-based).
Stands in for Cloud APIs / Kubernetes / Airflow / IoT / APM / SIEM feeds.
"""
import random
import time
from faker import Faker

fake = Faker()


def generate_cluster_failure_scenario() -> list[dict]:
    """
    Representative scenario from the use case doc:
    Cluster provisioning failure -> ETL delay -> IoT anomaly -> dashboard disruption.
    """
    now = time.time()
    events = [
        {
            "event_id": fake.uuid4(),
            "system": "cluster",
            "type": "provisioning_failure",
            "severity": "high",
            "message": "Cluster node startup failed: image tag mismatch (expected v2.4.1, got v2.3.9)",
            "timestamp": now - 300,
            "metric": {"startup_time_s": 480, "expected_s": 90},
        },
        {
            "event_id": fake.uuid4(),
            "system": "etl_pipeline",
            "type": "delay",
            "severity": "medium",
            "message": "ETL job 'daily_ingest' delayed by 22 minutes, upstream cluster unavailable",
            "timestamp": now - 240,
            "metric": {"delay_minutes": 22, "sla_minutes": 10},
        },
        {
            "event_id": fake.uuid4(),
            "system": "iot_gateway",
            "type": "sensor_anomaly",
            "severity": "low",
            "message": "Sensor batch ingestion latency spike on edge gateway EG-14",
            "timestamp": now - 180,
            "metric": {"latency_ms": 4200, "baseline_ms": 300},
        },
        {
            "event_id": fake.uuid4(),
            "system": "dashboard",
            "type": "stale_data",
            "severity": "medium",
            "message": "Ops dashboard showing data older than 30 minutes",
            "timestamp": now - 60,
            "metric": {"staleness_minutes": 34},
        },
    ]
    random.shuffle(events[1:])  # keep cluster event first (root)
    return events


def generate_random_noise_event() -> dict:
    """A low-severity, non-cascading event — used to test 'skip_llm' routing."""
    return {
        "event_id": fake.uuid4(),
        "system": random.choice(["cache", "auth_service", "batch_job"]),
        "type": "minor_latency",
        "severity": "low",
        "message": "Minor latency blip, self-resolved",
        "timestamp": time.time(),
        "metric": {"latency_ms": 150, "baseline_ms": 100},
    }


def generate_cloudops_scenario() -> list[dict]:
    """
    CloudOps scenario: a VM instance group becomes unresponsive, causing the
    load balancer to fail health checks, which in turn degrades the CDN
    (stale cache) and slows object storage reads for logging/backups.
    """
    now = time.time()
    events = [
        {
            "event_id": fake.uuid4(),
            "system": "vm_instance",
            "type": "instance_unresponsive",
            "severity": "high",
            "message": "Autoscaling group 'web-asg-2' has 3/6 instances failing health checks "
                       "after a memory leak in the latest deploy",
            "timestamp": now - 300,
            "metric": {"unhealthy_instances": 3, "total_instances": 6},
        },
        {
            "event_id": fake.uuid4(),
            "system": "load_balancer",
            "type": "health_check_failure",
            "severity": "high",
            "message": "Load balancer 'lb-web-prod' error rate at 18%, above 2% baseline",
            "timestamp": now - 240,
            "metric": {"error_rate_pct": 18, "baseline_pct": 2},
        },
        {
            "event_id": fake.uuid4(),
            "system": "cdn",
            "type": "stale_cache",
            "severity": "medium",
            "message": "CDN edge nodes serving stale content due to origin timeouts",
            "timestamp": now - 180,
            "metric": {"origin_timeout_pct": 12, "baseline_pct": 1},
        },
        {
            "event_id": fake.uuid4(),
            "system": "object_storage",
            "type": "elevated_latency",
            "severity": "low",
            "message": "Object storage read latency elevated for backup/log writes",
            "timestamp": now - 90,
            "metric": {"latency_ms": 900, "baseline_ms": 200},
        },
    ]
    random.shuffle(events[1:])
    return events


def generate_dataops_scenario() -> list[dict]:
    """
    DataOps scenario: an Airflow DAG fails on a schema-drift error, causing
    the downstream dbt transformation job to fail, which leaves the data
    warehouse stale and breaks BI dashboard freshness SLAs.
    """
    now = time.time()
    events = [
        {
            "event_id": fake.uuid4(),
            "system": "airflow_dag",
            "type": "task_failure",
            "severity": "high",
            "message": "DAG 'ingest_orders_daily' failed at task 'extract_source' — "
                       "upstream schema drift added an unexpected column",
            "timestamp": now - 300,
            "metric": {"failed_tasks": 1, "total_tasks": 6},
        },
        {
            "event_id": fake.uuid4(),
            "system": "dbt_job",
            "type": "model_build_failure",
            "severity": "high",
            "message": "dbt model 'fct_orders' failed to build — missing upstream source data",
            "timestamp": now - 240,
            "metric": {"failed_models": 2, "total_models": 18},
        },
        {
            "event_id": fake.uuid4(),
            "system": "data_warehouse",
            "type": "stale_table",
            "severity": "medium",
            "message": "Table 'analytics.fct_orders' has not been refreshed in 6 hours (SLA: 1 hour)",
            "timestamp": now - 150,
            "metric": {"staleness_minutes": 360, "sla_minutes": 60},
        },
        {
            "event_id": fake.uuid4(),
            "system": "bi_dashboard",
            "type": "freshness_breach",
            "severity": "medium",
            "message": "Revenue dashboard flagged stale by data-freshness monitor",
            "timestamp": now - 60,
            "metric": {"staleness_minutes": 340},
        },
    ]
    random.shuffle(events[1:])
    return events


def generate_secops_scenario() -> list[dict]:
    """
    SecOps scenario: a brute-force login campaign against an auth service
    trips SIEM correlation rules, triggers a WAF block, and — if the source
    isn't contained — risks account lockout cascading to the alerting
    dashboard showing a rising incident queue.
    """
    now = time.time()
    events = [
        {
            "event_id": fake.uuid4(),
            "system": "auth_service",
            "type": "brute_force_attempt",
            "severity": "high",
            "message": "247 failed login attempts for user 'admin@corp.io' from IP 185.220.101.7 "
                       "in the last 5 minutes",
            "timestamp": now - 300,
            "metric": {"failed_attempts": 247, "baseline_attempts": 5},
        },
        {
            "event_id": fake.uuid4(),
            "system": "siem",
            "type": "correlation_alert",
            "severity": "high",
            "message": "SIEM correlation rule 'credential-stuffing-v3' triggered — "
                       "matches known botnet signature",
            "timestamp": now - 240,
            "metric": {"confidence_pct": 92, "baseline_pct": 20},
        },
        {
            "event_id": fake.uuid4(),
            "system": "waf",
            "type": "block_threshold_reached",
            "severity": "medium",
            "message": "WAF rate-limiting threshold reached for source IP range 185.220.101.0/24",
            "timestamp": now - 150,
            "metric": {"requests_per_min": 480, "baseline_per_min": 30},
        },
        {
            "event_id": fake.uuid4(),
            "system": "alert_dashboard",
            "type": "queue_spike",
            "severity": "low",
            "message": "Security alert queue depth rising, 14 unacknowledged incidents",
            "timestamp": now - 60,
            "metric": {"latency_ms": 1200, "baseline_ms": 100},
        },
    ]
    random.shuffle(events[1:])
    return events


def generate_mlops_scenario() -> list[dict]:
    """
    MLOps scenario: the model monitor detects feature/prediction drift on a
    production model, which triggers an automated retraining pipeline; a
    version conflict in the model registry then risks serving a degraded
    model at the inference endpoint.
    """
    now = time.time()
    events = [
        {
            "event_id": fake.uuid4(),
            "system": "model_monitor",
            "type": "drift_detected",
            "severity": "high",
            "message": "Feature drift detected on model 'fraud_detector_v7' — "
                       "PSI score 0.34 (threshold 0.2) on 'transaction_amount'",
            "timestamp": now - 300,
            "metric": {"psi_score": 34, "threshold": 20},
        },
        {
            "event_id": fake.uuid4(),
            "system": "training_pipeline",
            "type": "retraining_triggered",
            "severity": "medium",
            "message": "Automated retraining job started for 'fraud_detector_v7' in response to drift alert",
            "timestamp": now - 240,
            "metric": {"duration_minutes": 45, "sla_minutes": 30},
        },
        {
            "event_id": fake.uuid4(),
            "system": "model_registry",
            "type": "version_conflict",
            "severity": "high",
            "message": "New candidate model 'fraud_detector_v8' failed validation gate — "
                       "precision dropped 6pts vs champion",
            "timestamp": now - 150,
            "metric": {"precision_drop_pts": 6, "max_allowed_drop_pts": 2},
        },
        {
            "event_id": fake.uuid4(),
            "system": "serving_endpoint",
            "type": "degraded_predictions",
            "severity": "medium",
            "message": "Inference endpoint latency and error rate elevated while registry resolves conflict",
            "timestamp": now - 60,
            "metric": {"latency_ms": 850, "baseline_ms": 120},
        },
    ]
    random.shuffle(events[1:])
    return events


def generate_finops_scenario() -> list[dict]:
    """
    FinOps scenario: the cost monitor flags an unexpected spend spike, which
    breaches a team's monthly budget threshold; investigation traces it to
    orphaned/idle resources left running, ultimately surfaced as a billing
    alert on the CXO cost dashboard.
    """
    now = time.time()
    events = [
        {
            "event_id": fake.uuid4(),
            "system": "cost_monitor",
            "type": "spend_anomaly",
            "severity": "high",
            "message": "Daily cloud spend for 'data-platform' project is $4,200, "
                       "312% above the 30-day rolling average of $1,020",
            "timestamp": now - 300,
            "metric": {"spend_usd": 4200, "baseline_usd": 1020},
        },
        {
            "event_id": fake.uuid4(),
            "system": "budget_alert",
            "type": "threshold_breach",
            "severity": "high",
            "message": "Monthly budget for 'data-platform' project is projected to exceed cap by 38%",
            "timestamp": now - 240,
            "metric": {"projected_overage_pct": 38, "threshold_pct": 10},
        },
        {
            "event_id": fake.uuid4(),
            "system": "resource_inventory",
            "type": "orphaned_resources",
            "severity": "medium",
            "message": "14 unattached GPU instances found running with 0% utilization for 6+ days",
            "timestamp": now - 150,
            "metric": {"idle_instances": 14, "utilization_pct": 0},
        },
        {
            "event_id": fake.uuid4(),
            "system": "billing_dashboard",
            "type": "alert_surfaced",
            "severity": "low",
            "message": "CXO cost dashboard flagged 'data-platform' as a top-3 budget risk this month",
            "timestamp": now - 60,
            "metric": {"staleness_minutes": 15},
        },
    ]
    random.shuffle(events[1:])
    return events
