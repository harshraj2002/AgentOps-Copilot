# AgentOps Copilot — Streamlit app container.
# Ollama is NOT bundled here — run it separately (host install, or the
# `ollama` service in docker-compose.yml) since it benefits from direct
# GPU/host access. This container just runs the Python app and talks to
# Ollama over the network via OLLAMA_BASE_URL.

FROM python:3.11-slim

WORKDIR /app

# System deps for chromadb / sqlite
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Local storage volume mount point (SQLite + ChromaDB persist here)
VOLUME ["/app/storage/db"]

EXPOSE 8501

# When running in Docker, point this at your Ollama host, e.g.:
#   docker run -e OLLAMA_BASE_URL=http://host.docker.internal:11434 ...
ENV OLLAMA_BASE_URL=http://host.docker.internal:11434

CMD ["streamlit", "run", "ui/app.py", "--server.address=0.0.0.0", "--server.port=8501"]
