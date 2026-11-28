# AgentOps Copilot — Intelligent Operations Copilot

A working proof-of-concept of the **Adaptive Intelligence Fabric** Operations
Copilot use case, built entirely with free, local tools:

- **Ollama** — local LLM runtime (no API cost)
- **LangChain** — LLM chains / RAG
- **LangGraph** — multi-agent orchestration (StateGraph)
- **ChromaDB** — local vector store (Memory Agent / RAG)
- **NetworkX** — dependency graph (Correlation Agent)
- **scikit-learn** — anomaly detection & risk scoring
- **SQLite** — audit log, cost log, outcome history
- **Streamlit** — Copilot chat UI + dashboards
- **Faker** — synthetic enterprise event generator

## What it demonstrates

1. **Selective GenAI use** — an Intelligence Router Agent decides, per incident,
   whether to skip the LLM entirely, use a small local model, use a larger local
   model, or escalate to a human — and logs the reason every time.
2. **Adaptive orchestration** — an Orchestration Agent plans which agents run,
   in what order, and can re-trigger the pipeline on new events.
3. **Governed, closed-loop remediation** — a Governance Agent gates any
   corrective action behind a policy check before a (simulated) Remediation
   Agent "acts."
4. **Explainability & cost tracking** — every decision (routing, approval,
   confidence) is logged to SQLite and visible in the Streamlit dashboard.
5. **Pluggable domains** — six domains (AIOps, CloudOps, DataOps, SecOps,
   MLOps, FinOps) run through the identical orchestration graph, router,
   governance gate, and remediation loop — only the adapter and its four
   supporting tables (dependency graph, recommendation, simulation,
   remediation actions) differ per domain.

## Project status

| Area | Status |
|---|---|
| Deterministic agents (Orchestration, Detection, Correlation, Risk, Governance, Outcome Integrity, Remediation, Cost Optimization) | ✅ Built and tested (executed, not just reviewed) |
| All 6 domain adapters (AIOps, CloudOps, DataOps, SecOps, MLOps, FinOps) | ✅ Built and tested end-to-end, selectable via CLI (`--domain`) and Streamlit dropdown |
| LLM-dependent agents (RCA, Memory/RAG, Recommendation, Router's pattern-match) | ✅ Executed and verified via mocked-Ollama unit tests (`tests/test_llm_agents.py`) — prompt composition, response parsing, model selection, and rule-based fallback are all genuinely tested, not just reviewed |
| Full LangGraph StateGraph | ✅ Compiles successfully with all 13 nodes wired (verified via `build_graph()`) |
| Streamlit UI | ✅ Syntax-validated, domain dropdown wired |
| CI (GitHub Actions) | ✅ `.github/workflows/ci.yml` — runs the full test suite (17 tests) on every push/PR across Python 3.10–3.12, plus a Docker build sanity check |
| Unit tests for LLM-path nodes (mocked Ollama) | ✅ `tests/test_llm_agents.py` — 12 tests covering RCA, Recommendation, Memory, and Router logic without requiring a live Ollama server |

### What's still worth doing on your machine

Everything above is genuinely executed and passing — but one thing can only
be verified with real hardware: **running the pipeline against an actual
running Ollama instance** (`make demo` / `streamlit run ui/app.py` after
`make ollama-pull`), to confirm real model output quality and latency. The
mocked tests prove the code paths are correct; they can't tell you whether
`llama3.2:1b`'s actual root-cause explanations read well for your incidents.

## Architecture

See [`architecture/architecture.md`](architecture/architecture.md) for the full
diagram and component descriptions.

## Folder structure

```
agentops-copilot/
├── README.md
├── requirements.txt
├── pyproject.toml            # pip-installable packaging config
├── Makefile                  # common dev commands (install, test, demo, ui...)
├── Dockerfile                 # containerize the Streamlit app
├── docker-compose.yml         # optional: app + Ollama, fully containerized
├── .gitignore
├── .env.example
├── .github/
│   └── workflows/
│       └── ci.yml             # GitHub Actions: runs full test suite on push/PR
├── config/
│   ├── settings.py          # central config (model names, thresholds, paths)
│   └── policies.yaml        # governance policy rules (per action, per domain)
├── data/
│   └── simulator.py         # synthetic event generators — one per domain
├── storage/
│   ├── db.py                 # SQLite: audit log, cost log, outcome history
│   └── vector_store.py       # ChromaDB wrapper for RAG / Memory Agent
├── agents/
│   ├── orchestration_agent.py     # Layer 0 — plans execution path
│   ├── detection_agent.py         # Layer 2 — anomaly detection (sklearn)
│   ├── correlation_agent.py       # Layer 3 — dependency graphs (networkx, multi-domain)
│   ├── risk_agent.py              # Layer 4 — SLA breach risk scoring
│   ├── router_agent.py            # Layer 5 — Intelligence Router / Decision Router
│   ├── rca_agent.py               # Layer 6 — Root Cause Analysis (Ollama LLM)
│   ├── memory_agent.py            # Layer 6 — RAG knowledge enrichment
│   ├── recommendation_agent.py    # Layer 6 — ranked recommendations (LLM + rule fallback)
│   ├── simulation_agent.py        # Layer 7 — what-if corrective action sim
│   ├── outcome_integrity_agent.py # Layer 9 — confidence / integrity check
│   ├── governance_agent.py        # Layer 8 — policy approval gate
│   ├── remediation_agent.py       # Layer 10 — simulated closed-loop action
│   ├── cost_optimization_agent.py # Layer 11 — cost & LLM-usage logging
│   └── copilot_agent.py           # Layer 13 — targeted Q&A over last analysis
├── adapters/
│   ├── base_adapter.py       # abstract DomainAdapter interface
│   ├── aiops_adapter.py      # AIOps — cluster/ETL cascade
│   ├── cloudops_adapter.py   # CloudOps — VM/load balancer/CDN cascade
│   ├── dataops_adapter.py    # DataOps — Airflow/dbt/warehouse cascade
│   ├── secops_adapter.py     # SecOps — brute-force/SIEM/WAF cascade
│   ├── mlops_adapter.py      # MLOps — model drift/registry cascade
│   └── finops_adapter.py     # FinOps — cost anomaly/budget cascade
├── graph/
│   ├── state.py              # shared LangGraph state schema (TypedDict)
│   └── build_graph.py        # wires all agents into the LangGraph StateGraph
├── ui/
│   └── app.py                 # Streamlit Copilot chat + dashboards (domain dropdown)
├── scripts/
│   └── run_demo.py            # CLI: runs any of the 6 domain scenarios end to end
└── tests/
    ├── test_pipeline.py       # smoke tests for the deterministic pipeline
    └── test_llm_agents.py     # mocked-Ollama tests for RCA/Memory/Recommendation/Router
```

## Setup

### 1. Install Ollama (local LLM runtime — free)
Download from https://ollama.com and install for your OS, then pull the models:

```bash
ollama pull llama3.2:1b        # small model — simple/known incidents
ollama pull llama3.1:8b        # large model — complex/novel incidents
ollama pull nomic-embed-text   # embeddings for RAG
```

Keep `ollama serve` running (it usually auto-starts).

### 2. Python environment

```bash
cd agentops-copilot
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Run the CLI demo (no UI)

```bash
python scripts/run_demo.py                    # defaults to AIOps
python scripts/run_demo.py --domain cloudops
python scripts/run_demo.py --domain dataops
python scripts/run_demo.py --domain secops
python scripts/run_demo.py --domain mlops
python scripts/run_demo.py --domain finops
python scripts/run_demo.py --list              # show available domains
```

This simulates the chosen domain's cascade scenario end-to-end and prints
every agent's decision, the final recommendation, and the cost log.

### 4. Run the Streamlit Copilot

```bash
streamlit run ui/app.py
```

Opens a chat interface + live dashboards (routing decisions, cost savings,
governance audit trail, outcome confidence). Pick any of the 6 domains from
the dropdown before clicking "Simulate incident."

## Notes on "free"

Everything runs 100% locally with no paid API keys. The only requirement is
enough RAM/CPU (or GPU) to run Ollama's small models — `llama3.2:1b` runs
comfortably on most laptops.

## Using the Makefile

Common commands are wrapped in a `Makefile`:

```bash
make install       # pip install -r requirements.txt
make ollama-pull    # pull the 3 required local models
make test           # run smoke tests
make demo           # run the CLI end-to-end demo
make ui             # launch the Streamlit Copilot
make reset-db       # clear local SQLite + ChromaDB data
make clean           # remove __pycache__ / build artifacts
```

## Running with Docker

Two options:

**A. Ollama on your host, app in Docker** (simplest if you already have Ollama installed):

```bash
docker build -t agentops-copilot .
docker run -p 8501:8501 \
  -e OLLAMA_BASE_URL=http://host.docker.internal:11434 \
  -v $(pwd)/storage/db:/app/storage/db \
  agentops-copilot
```

**B. Fully containerized** (app + Ollama both in Docker, via `docker-compose.yml`):

```bash
docker compose up --build
docker compose exec ollama ollama pull llama3.2:1b
docker compose exec ollama ollama pull llama3.1:8b
docker compose exec ollama ollama pull nomic-embed-text
```

Then open http://localhost:8501. Note: without GPU passthrough configured in
Docker, containerized Ollama will run on CPU — the host-install route (A) is
usually faster for local development.

## Installing as a package (optional)

```bash
pip install -e .          # editable install, uses pyproject.toml
agentops-demo               # runs the CLI demo via the entry point
```
