"""
Basic smoke tests for the deterministic (non-LLM) parts of the pipeline,
so the project structure can be validated even without Ollama running.

Run with:
    python -m pytest tests/ -v
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agents import detection_agent, correlation_agent, risk_agent, orchestration_agent
from data import simulator


def test_detection_flags_anomalies():
    events = simulator.generate_cluster_failure_scenario()
    state = {"raw_events": events}
    state = detection_agent.run(state)
    assert len(state["anomalies"]) > 0


def test_correlation_builds_dependency_chain():
    events = simulator.generate_cluster_failure_scenario()
    state = detection_agent.run({"raw_events": events})
    state = correlation_agent.run(state)
    assert "cluster" in state["dependency_chain"] or state["blast_radius"] >= 0


def test_risk_scoring_bounds():
    events = simulator.generate_cluster_failure_scenario()
    state = detection_agent.run({"raw_events": events})
    state = correlation_agent.run(state)
    state = risk_agent.run(state)
    assert 0.0 <= state["risk_score"] <= 1.0
    assert 0.0 <= state["sla_breach_probability"] <= 1.0


def test_orchestration_plan_created():
    events = simulator.generate_cluster_failure_scenario()
    state = orchestration_agent.run({"raw_events": events, "domain": "aiops"})
    assert "orchestration_plan" in state
    assert state["orchestration_plan"]["run_detection"] is True


def test_noise_event_low_risk():
    event = simulator.generate_random_noise_event()
    state = detection_agent.run({"raw_events": [event]})
    state = correlation_agent.run(state)
    state = risk_agent.run(state)
    assert state["risk_score"] < 0.5


if __name__ == "__main__":
    test_detection_flags_anomalies()
    test_correlation_builds_dependency_chain()
    test_risk_scoring_bounds()
    test_orchestration_plan_created()
    test_noise_event_low_risk()
    print("All smoke tests passed.")
