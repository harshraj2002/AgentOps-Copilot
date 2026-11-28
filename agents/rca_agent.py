"""
Root Cause Analysis Agent — Layer 6 (GenAI).
Uses a local Ollama model (small or large, chosen by the Router Agent)
to produce an explainable root cause narrative from structured evidence.
"""
import time
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from config import settings
from storage import db

PROMPT = ChatPromptTemplate.from_template(
    """You are an SRE root-cause-analysis assistant. Given the anomalies and
dependency chain below, explain the most likely root cause and the cascading
impact in 3-5 concise sentences. Be specific and evidence-based. Do not invent
systems that are not listed.

Anomalies:
{anomalies}

Dependency chain (order of impact):
{dependency_chain}

Risk score: {risk_score}

Respond with plain text only, no markdown headers."""
)


def _model_for(route_decision: str) -> str:
    return settings.OLLAMA_LARGE_MODEL if route_decision == "large_llm" else settings.OLLAMA_SMALL_MODEL


def run(state: dict) -> dict:
    start = time.time()
    model_name = _model_for(state.get("route_decision", "small_llm"))

    llm = ChatOllama(model=model_name, base_url=settings.OLLAMA_BASE_URL, temperature=0.2)
    chain = PROMPT | llm

    anomalies_text = "\n".join(
        f"- [{a.get('severity')}] {a.get('system')}: {a.get('message')} (deviation={a.get('deviation_score')})"
        for a in state.get("anomalies", [])
    ) or "None detected."

    dep_chain_text = " -> ".join(state.get("dependency_chain", [])) or "N/A"

    response = chain.invoke(
        {
            "anomalies": anomalies_text,
            "dependency_chain": dep_chain_text,
            "risk_score": state.get("risk_score", 0.0),
        }
    )

    root_cause_text = response.content if hasattr(response, "content") else str(response)

    state["root_cause"] = root_cause_text
    state["root_cause_evidence"] = [a.get("message") for a in state.get("anomalies", [])]

    # rough token estimate (chars/4) since Ollama doesn't always return usage metadata locally
    tokens_estimate = int((len(anomalies_text) + len(dep_chain_text) + len(root_cause_text)) / 4)

    db.log_cost(
        step="rca_agent",
        model_used=model_name,
        latency_ms=(time.time() - start) * 1000,
        tokens_estimate=tokens_estimate,
        llm_invoked=True,
    )
    return state
