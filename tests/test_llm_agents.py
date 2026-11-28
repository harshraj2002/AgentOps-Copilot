"""
Unit tests for the LLM-dependent agents (RCA, Memory, Recommendation, and the
Router Agent's knowledge-pattern check), using mocks instead of a live Ollama
server. This lets the LLM-touching code paths be exercised and verified in
any environment — including CI — without requiring Ollama to be installed.

These tests mock at the `ChatOllama` / `vector_store.query_knowledge`
boundary, so everything downstream of the mock (prompt formatting, response
parsing, state mutation, fallback logic, cost logging) is exercised for real.

Run with:
    python -m pytest tests/test_llm_agents.py -v
or:
    python tests/test_llm_agents.py
"""
import sys
import json
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda


def _fake_chat_ollama(fixed_response_text: str):
    """
    Returns a factory that mimics `ChatOllama(model=..., base_url=..., temperature=...)`.
    The returned object is a real LangChain Runnable (RunnableLambda), so
    `PROMPT | llm` composition and `.invoke()` work exactly as they would
    with a real ChatOllama — only the final generation step is faked.
    """
    def _factory(*args, **kwargs):
        return RunnableLambda(lambda _prompt_value: AIMessage(content=fixed_response_text))
    return _factory


# ---------------------------------------------------------------------------
# RCA Agent
# ---------------------------------------------------------------------------
def test_rca_agent_produces_root_cause_text():
    from agents import rca_agent

    fake_text = "The cluster failed due to a misconfigured image tag, cascading into ETL delays."
    with patch("agents.rca_agent.ChatOllama", new=_fake_chat_ollama(fake_text)):
        state = {
            "route_decision": "small_llm",
            "anomalies": [{"severity": "high", "system": "cluster", "message": "provisioning failure", "deviation_score": 5.3}],
            "dependency_chain": ["cluster", "etl_pipeline"],
            "risk_score": 0.7,
        }
        result = rca_agent.run(state)

    assert result["root_cause"] == fake_text
    assert result["root_cause_evidence"] == ["provisioning failure"]


def test_rca_agent_picks_large_model_for_large_llm_route():
    from agents import rca_agent
    from config import settings

    captured = {}

    def _factory(*args, **kwargs):
        captured["model"] = kwargs.get("model")
        return RunnableLambda(lambda _p: AIMessage(content="root cause text"))

    with patch("agents.rca_agent.ChatOllama", new=_factory):
        state = {"route_decision": "large_llm", "anomalies": [], "dependency_chain": [], "risk_score": 0.9}
        rca_agent.run(state)

    assert captured["model"] == settings.OLLAMA_LARGE_MODEL


def test_rca_agent_picks_small_model_for_small_llm_route():
    from agents import rca_agent
    from config import settings

    captured = {}

    def _factory(*args, **kwargs):
        captured["model"] = kwargs.get("model")
        return RunnableLambda(lambda _p: AIMessage(content="root cause text"))

    with patch("agents.rca_agent.ChatOllama", new=_factory):
        state = {"route_decision": "small_llm", "anomalies": [], "dependency_chain": [], "risk_score": 0.4}
        rca_agent.run(state)

    assert captured["model"] == settings.OLLAMA_SMALL_MODEL


# ---------------------------------------------------------------------------
# Recommendation Agent
# ---------------------------------------------------------------------------
def test_recommendation_agent_parses_valid_llm_json():
    from agents import recommendation_agent

    fake_json = json.dumps([
        {"action": "restart_cluster", "confidence": 0.82, "expected_outcome": "Cluster recovers."}
    ])
    with patch("agents.recommendation_agent.ChatOllama", new=_fake_chat_ollama(fake_json)):
        state = {
            "route_decision": "large_llm",
            "root_cause": "misconfigured image",
            "retrieved_knowledge": [],
            "anomalies": [{"system": "cluster"}],
        }
        result = recommendation_agent.run(state)

    assert result["recommendations"] == [{"action": "restart_cluster", "confidence": 0.82, "expected_outcome": "Cluster recovers."}]


def test_recommendation_agent_falls_back_to_rules_on_malformed_llm_output():
    """If the LLM doesn't return valid JSON, the agent must fall back to the
    rule-based table rather than crash or return garbage to the user."""
    from agents import recommendation_agent

    garbled_text = "Sure! Here's my answer without any JSON at all, sorry about that."
    with patch("agents.recommendation_agent.ChatOllama", new=_fake_chat_ollama(garbled_text)):
        state = {
            "route_decision": "small_llm",
            "root_cause": "test",
            "retrieved_knowledge": [],
            "anomalies": [{"system": "cluster"}],
        }
        result = recommendation_agent.run(state)

    # Falls back to RULE_BASED_ACTIONS["cluster"]
    assert result["recommendations"][0]["action"] == "restart_cluster"


def test_recommendation_agent_skip_llm_path_never_touches_chatollama():
    """On the skip_llm route, ChatOllama must not be instantiated at all —
    this is the core 'selective GenAI use' guarantee."""
    from agents import recommendation_agent

    with patch("agents.recommendation_agent.ChatOllama") as mock_chat_ollama:
        state = {"route_decision": "skip_llm", "anomalies": [{"system": "cluster"}]}
        result = recommendation_agent.run(state)

    mock_chat_ollama.assert_not_called()
    assert result["recommendations"][0]["action"] == "restart_cluster"


# ---------------------------------------------------------------------------
# Memory Agent (RAG)
# ---------------------------------------------------------------------------
def test_memory_agent_retrieves_and_stores_knowledge():
    from agents import memory_agent

    fake_hits = [
        {"text": "Cluster restart resolved a similar incident.", "metadata": {"action": "restart_cluster", "success": True}, "distance": 0.12}
    ]
    with patch("agents.memory_agent.vector_store.query_knowledge", return_value=fake_hits) as mock_query:
        state = {"root_cause": "cluster misconfiguration", "anomalies": []}
        result = memory_agent.run(state)

    mock_query.assert_called_once()
    assert result["retrieved_knowledge"] == fake_hits


def test_memory_agent_handles_empty_query_gracefully():
    from agents import memory_agent

    state = {"anomalies": []}  # no root_cause, no anomaly messages -> empty query
    result = memory_agent.run(state)

    assert result["retrieved_knowledge"] == []


# ---------------------------------------------------------------------------
# Router Agent — known-pattern check (uses vector_store, not an LLM call)
# ---------------------------------------------------------------------------
def test_router_treats_close_vector_match_as_known_pattern():
    from agents import router_agent

    close_match = [{"text": "...", "metadata": {}, "distance": 0.1}]  # < 0.35 threshold
    with patch("agents.router_agent.vector_store.query_knowledge", return_value=close_match):
        result = router_agent._is_known_pattern([{"message": "cluster failed"}])

    assert result is True


def test_router_treats_far_vector_match_as_novel():
    from agents import router_agent

    far_match = [{"text": "...", "metadata": {}, "distance": 0.9}]  # >= 0.35 threshold
    with patch("agents.router_agent.vector_store.query_knowledge", return_value=far_match):
        result = router_agent._is_known_pattern([{"message": "totally new incident"}])

    assert result is False


def test_router_full_decision_low_risk_known_pattern_skips_llm():
    from agents import router_agent

    close_match = [{"text": "...", "metadata": {}, "distance": 0.1}]
    with patch("agents.router_agent.vector_store.query_knowledge", return_value=close_match):
        state = {"risk_score": 0.1, "blast_radius": 1, "anomalies": [{"message": "known issue"}]}
        decision = router_agent.decide(state)

    assert decision == "skip_llm"


def test_router_high_risk_always_escalates_regardless_of_pattern():
    from agents import router_agent
    from config import settings

    close_match = [{"text": "...", "metadata": {}, "distance": 0.1}]
    with patch("agents.router_agent.vector_store.query_knowledge", return_value=close_match):
        state = {"risk_score": settings.RISK_ESCALATE_THRESHOLD + 0.01, "blast_radius": 10, "anomalies": [{"message": "x"}]}
        decision = router_agent.decide(state)

    assert decision == "escalate"


if __name__ == "__main__":
    tests = [
        test_rca_agent_produces_root_cause_text,
        test_rca_agent_picks_large_model_for_large_llm_route,
        test_rca_agent_picks_small_model_for_small_llm_route,
        test_recommendation_agent_parses_valid_llm_json,
        test_recommendation_agent_falls_back_to_rules_on_malformed_llm_output,
        test_recommendation_agent_skip_llm_path_never_touches_chatollama,
        test_memory_agent_retrieves_and_stores_knowledge,
        test_memory_agent_handles_empty_query_gracefully,
        test_router_treats_close_vector_match_as_known_pattern,
        test_router_treats_far_vector_match_as_novel,
        test_router_full_decision_low_risk_known_pattern_skips_llm,
        test_router_high_risk_always_escalates_regardless_of_pattern,
    ]
    for t in tests:
        t()
        print(f"PASS: {t.__name__}")
    print(f"\nAll {len(tests)} mocked LLM-agent tests passed.")
