# AgentOps Copilot — Architecture

This is the free/local implementation of the Adaptive Intelligence Fabric
reference architecture, scaled down from the enterprise diagram to run
entirely on local, no-cost tools while preserving every architectural layer.

## 1. High-level architecture diagram

```
 USERS
   Ops Teams | SREs | Copilot chat/dashboard user
                                     │
                                     ▼
                     ┌───────────────────────────────────┐
                     │        OPERATIONS COPILOT          │
                     │   Streamlit Chat • Dashboards      │
                     └───────────────────────────────────┘
                                     │
══════════════════════════════════════════════════════════════════════
                 AGENT ORCHESTRATION & CONTROL LAYER  (LangGraph)
══════════════════════════════════════════════════════════════════════
        ┌──────────────────────────────────────────────────────┐
        │       Adaptive Orchestration Agent  (entry node)       │
        │   Plans execution path • parallel fan-out • re-trigger │
        └──────────────────────────────────────────────────────┘
             │
             ▼
     ┌─────────────┐     ┌───────────────┐     ┌─────────────┐
     │  Detection  │────▶│  Correlation  │────▶│    Risk     │
     │   Agent     │     │    Agent      │     │   Agent     │
     └─────────────┘     └───────────────┘     └─────────────┘
                                                        │
                                                        ▼
                                    ┌──────────────────────────────────┐
                                    │  Intelligence Router Agent        │
                                    │  (Decision Router / Model Select) │
                                    └──────────────────────────────────┘
                                       │        │        │        │
                              skip_llm│  small_llm  large_llm  escalate
                                       │        │        │        │
                                       ▼        ▼        ▼        ▼
                                  ┌────────┐┌────────┐┌────────┐┌──────────┐
                                  │ Recomm.││  RCA   ││  RCA   ││ Escalate │
                                  │ (rules)││(small  ││(large  ││ to SME   │
                                  │        ││ Ollama)││ Ollama)││          │
                                  └────────┘└───┬────┘└───┬────┘└──────────┘
                                                 ▼         ▼
                                            ┌─────────────────┐
                                            │  Memory Agent    │
                                            │  (RAG / Chroma)  │
                                            └────────┬─────────┘
                                                      ▼
                                            ┌─────────────────┐
                                            │ Recommendation   │
                                            │     Agent        │
                                            └────────┬─────────┘
                                                      │
                                     (orchestration plan decides)
                                          │                    │
                                    run_simulation        skip_simulation
                                          ▼                    │
                                  ┌───────────────┐            │
                                  │  Simulation   │            │
                                  │    Agent      │            │
                                  └───────┬───────┘            │
                                          └─────────┬──────────┘
                                                     ▼
                                          ┌─────────────────────┐
                                          │ Outcome Integrity    │
                                          │       Agent           │
                                          └──────────┬──────────┘
                                                     ▼
                                          ┌─────────────────────┐
                                          │  Governance Agent     │
                                          │ (policy approval gate)│
                                          └──────────┬──────────┘
                                                     ▼
                                          ┌─────────────────────┐
                                          │  Remediation Agent    │
                                          │ (simulated, gated)    │
                                          └──────────┬──────────┘
                                                     ▼
                                          ┌─────────────────────┐
                                          │ Cost Optimization      │
                                          │ Agent (final response) │
                                          └──────────┬──────────┘
                                                     ▼
                                              Copilot Response

══════════════════════════════════════════════════════════════════════
     DOMAIN ADAPTER LAYER  (thin, pluggable)
══════════════════════════════════════════════════════════════════════
 ┌────────────────┐  ┌──────────────┐  ┌──────────────┐
 │ AIOpsAdapter    │  │ CloudOpsAdapter│ │ ... (future) │
 │ (implemented)   │  │  (stub only)   │ │              │
 └────────────────┘  └──────────────┘  └──────────────┘

══════════════════════════════════════════════════════════════════════
                 ADAPTIVE INTELLIGENCE FABRIC — free substitutes
══════════════════════════════════════════════════════════════════════
 Rules (python)  |  ML (scikit-learn)  |  Graph (NetworkX)  |  LLM Gateway (Ollama, local)

══════════════════════════════════════════════════════════════════════
                    KNOWLEDGE & DATA FABRIC
══════════════════════════════════════════════════════════════════════
 SQLite (audit log, cost log, outcome history)
 ChromaDB (vector store / knowledge base)
 policies.yaml (governance rules)

══════════════════════════════════════════════════════════════════════
                   ENTERPRISE DATA SOURCES (simulated)
══════════════════════════════════════════════════════════════════════
 Faker-based synthetic event generator (data/simulator.py)
 — stands in for Cloud APIs / Kubernetes / Airflow / IoT / APM / SIEM
```

## 2. Two-tier orchestration design

| Tier | Agent | Scope | Decision |
|---|---|---|---|
| Global | **Adaptive Orchestration Agent** | Whole pipeline | Which agents run at all, parallel fan-out, whether to re-trigger on new events |
| Local | **Intelligence Router Agent** | Single decision point | Which LLM (if any) to use for this specific incident |

This mirrors the reference diagram's split between the "Orchestrator /
Workflow Agent" and the "Intelligence Router Agent" / "Model Selection
Agent" — kept as two distinct nodes rather than merged, so each can evolve
independently (e.g., the Orchestration Agent could later become
LLM-assisted for genuinely dynamic planning, without touching routing logic).

## 3. Agent-to-layer mapping

| Layer | Agent(s) | GenAI? | Module |
|---|---|---|---|
| 0 | Adaptive Orchestration Agent | No | `agents/orchestration_agent.py` |
| 1 | Data Simulation | No | `data/simulator.py` |
| 2 | Detection (Observer + Behavioral) | No | `agents/detection_agent.py` |
| 3 | Correlation (Dependency Intelligence) | No | `agents/correlation_agent.py` |
| 4 | Risk Prediction | No | `agents/risk_agent.py` |
| 5 | Intelligence Router (Decision Router) | No (decides GenAI use) | `agents/router_agent.py` |
| 6 | RCA, Memory (RAG), Recommendation | **Yes** (Ollama) | `agents/rca_agent.py`, `memory_agent.py`, `recommendation_agent.py` |
| 7 | Simulation (what-if) | No | `agents/simulation_agent.py` |
| 8 | Governance (policy gate) | No | `agents/governance_agent.py` |
| 9 | Outcome Integrity | No | `agents/outcome_integrity_agent.py` |
| 10 | Remediation (simulated closed-loop) | No | `agents/remediation_agent.py` |
| 11 | Cost Optimization | No | `agents/cost_optimization_agent.py` |

Consistent with the use case document's principle: **GenAI is applied only
in RCA, Recommendation, and Knowledge Synthesis** — never in detection,
dependency modeling, or risk scoring.

## 4. Free-stack substitutions vs. the enterprise reference diagram

| Enterprise reference | This project's free substitute |
|---|---|
| Multi-cloud LLM Gateway (GPT/Claude/Gemini) | Ollama — single local gateway, two model sizes |
| PostgreSQL, Redis | SQLite (single file, zero-config) |
| Vector DB (managed) | ChromaDB (local, persistent) |
| Knowledge Graph / CMDB | NetworkX static graph |
| RBAC / SSO | `session.active_role` in `policies.yaml` (simulated role) |
| Cloud APIs, K8s, Airflow, SIEM, APM, ITSM, Kafka | Faker-based synthetic event generator |
| Feature Store, Forecasting/Optimization engines | Out of scope for POC — noted as future extension points |

## 5. Data flow summary

1. **AIOpsAdapter** generates/fetches raw events.
2. **Orchestration Agent** builds an execution plan from event characteristics.
3. **Detection → Correlation → Risk** run deterministically, producing a
   risk score and blast radius.
4. **Router Agent** picks a path based on risk, blast radius, and whether
   ChromaDB shows this matches a known historical pattern.
5. If GenAI is invoked: **RCA Agent** (Ollama) explains the root cause,
   **Memory Agent** enriches it via RAG, **Recommendation Agent** ranks
   corrective actions (LLM or rule-based fallback).
6. **Orchestration Agent**'s plan decides if the **Simulation Agent** runs
   a what-if comparison.
7. **Outcome Integrity Agent** blends model confidence with real historical
   success rates from SQLite.
8. **Governance Agent** checks the top action against `policies.yaml`
   (role, blast radius, destructiveness) → approved / pending / denied.
9. **Remediation Agent** executes a simulated action only if approved, and
   logs the outcome back into SQLite (closing the loop for future Outcome
   Integrity checks).
10. **Cost Optimization Agent** summarizes LLM-vs-rule-based step counts and
    assembles the final Copilot response.

## 6. Extensibility points

- **New domain**: implement `DomainAdapter` in `adapters/`, no changes to `agents/`.
- **New LLM provider** (e.g., swap Ollama for a cloud model later): only
  `rca_agent.py` and `recommendation_agent.py` need a new chat-model client;
  routing logic in `router_agent.py` is provider-agnostic.
- **Smarter orchestration**: `orchestration_agent.py`'s `run()` currently
  uses heuristics; it can be swapped for an LLM-assisted planner without
  changing any downstream node, since it only writes a plan dict to state.
- **Real remediation**: replace the stub functions in
  `remediation_agent.py`'s `ACTION_MAP` with real API calls once you're
  ready to move past simulation — the governance gate in front of them
  doesn't change.
