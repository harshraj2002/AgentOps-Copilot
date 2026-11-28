"""
ChromaDB wrapper — local, free vector store used by the Memory Agent
for RAG over historical incidents/resolutions (Knowledge Enrichment step).
"""
import chromadb
from langchain_ollama import OllamaEmbeddings
from config import settings

_client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
_collection = _client.get_or_create_collection(name="incident_knowledge")

_embeddings = OllamaEmbeddings(
    model=settings.OLLAMA_EMBED_MODEL,
    base_url=settings.OLLAMA_BASE_URL,
)


def seed_knowledge_base(force: bool = False):
    """Seed with representative historical incidents (run once)."""
    if _collection.count() > 0 and not force:
        return

    docs = [
        {
            "id": "inc-001",
            "text": "Cluster provisioning failed due to a misconfigured VM image tag. "
                    "Restarting the cluster with the corrected image resolved the issue "
                    "within 8 minutes. No data loss.",
            "metadata": {"incident_type": "cluster_provisioning_failure", "action": "restart_cluster", "success": True},
        },
        {
            "id": "inc-002",
            "text": "ETL pipeline delay caused by upstream cluster outage. Root cause was "
                    "identical to a prior cluster image misconfiguration. Rollback of the "
                    "config to the last known-good version fixed it after restart failed once.",
            "metadata": {"incident_type": "etl_delay_cascade", "action": "rollback_config", "success": True},
        },
        {
            "id": "inc-003",
            "text": "IoT sensor anomaly traced to a network partition between edge gateway "
                    "and ingestion service. Scaling up ingestion resources restored throughput.",
            "metadata": {"incident_type": "iot_sensor_anomaly", "action": "scale_up_resources", "success": True},
        },
        {
            "id": "inc-004",
            "text": "Dashboard outage downstream of a database failover that was triggered "
                    "too aggressively, causing a secondary cascade. Manual failover reversal "
                    "was required; auto-failover policy was tightened afterward.",
            "metadata": {"incident_type": "dashboard_outage", "action": "failover_database", "success": False},
        },
    ]

    ids = [d["id"] for d in docs]
    texts = [d["text"] for d in docs]
    metadatas = [d["metadata"] for d in docs]
    embeddings = _embeddings.embed_documents(texts)

    _collection.add(ids=ids, documents=texts, metadatas=metadatas, embeddings=embeddings)


def query_knowledge(query_text: str, n_results: int = 3):
    query_embedding = _embeddings.embed_query(query_text)
    results = _collection.query(query_embeddings=[query_embedding], n_results=n_results)

    enriched = []
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    dists = results.get("distances", [[]])[0] if results.get("distances") else [None] * len(docs)

    for doc, meta, dist in zip(docs, metas, dists):
        enriched.append({"text": doc, "metadata": meta, "distance": dist})
    return enriched
