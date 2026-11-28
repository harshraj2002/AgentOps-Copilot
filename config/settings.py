"""
Central configuration for the AgentOps Copilot.
Loads from environment variables (.env) with sensible free/local defaults.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

# --- Ollama (local, free LLM runtime) ---
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_SMALL_MODEL = os.getenv("OLLAMA_SMALL_MODEL", "llama3.2:1b")
OLLAMA_LARGE_MODEL = os.getenv("OLLAMA_LARGE_MODEL", "llama3.1:8b")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")

# --- Storage paths ---
SQLITE_DB_PATH = str(ROOT_DIR / os.getenv("SQLITE_DB_PATH", "storage/db/agentops.db"))
CHROMA_PERSIST_DIR = str(ROOT_DIR / os.getenv("CHROMA_PERSIST_DIR", "storage/db/chroma"))

# --- Governance policy file ---
POLICY_FILE = str(ROOT_DIR / "config" / "policies.yaml")

# --- Risk / routing thresholds ---
RISK_ESCALATE_THRESHOLD = float(os.getenv("RISK_ESCALATE_THRESHOLD", 0.85))
RISK_LARGE_LLM_THRESHOLD = float(os.getenv("RISK_LARGE_LLM_THRESHOLD", 0.6))
RISK_SMALL_LLM_THRESHOLD = float(os.getenv("RISK_SMALL_LLM_THRESHOLD", 0.3))

# --- Outcome integrity ---
OUTCOME_CONFIDENCE_THRESHOLD = float(os.getenv("OUTCOME_CONFIDENCE_THRESHOLD", 0.55))

# Ensure storage dirs exist
Path(SQLITE_DB_PATH).parent.mkdir(parents=True, exist_ok=True)
Path(CHROMA_PERSIST_DIR).mkdir(parents=True, exist_ok=True)
