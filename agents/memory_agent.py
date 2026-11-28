"""
Memory Agent (Knowledge Hub) — Layer 6.
Retrieves relevant historical incidents/resolutions from ChromaDB to enrich
the root cause analysis and downstream recommendations (RAG).
"""
import time
from config import settings
from storage import db, vector_store


def run(state: dict) -> dict:
    start = time.time()

    query_text = state.get("root_cause") or " ".join(
        a.get("message", "") for a in state.get("anomalies", [])
    )

    results = vector_store.query_knowledge(query_text, n_results=3) if query_text else []
    state["retrieved_knowledge"] = results

    db.log_cost(
        step="memory_agent",
        model_used=f"embed:{settings.OLLAMA_EMBED_MODEL}",
        latency_ms=(time.time() - start) * 1000,
        tokens_estimate=len(query_text) // 4,
        llm_invoked=False,  # embeddings only, not a generative call
    )
    return state
