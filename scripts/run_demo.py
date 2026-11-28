"""
Runs a domain scenario end-to-end through the LangGraph pipeline and prints
every agent's decision — a quick way to validate the whole system without
the Streamlit UI.

Usage:
    python scripts/run_demo.py                    # defaults to AIOps
    python scripts/run_demo.py --domain cloudops
    python scripts/run_demo.py --domain dataops
    python scripts/run_demo.py --domain secops
    python scripts/run_demo.py --domain mlops
    python scripts/run_demo.py --domain finops
    python scripts/run_demo.py --list              # show available domains
"""
import sys
import json
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from adapters.aiops_adapter import AIOpsAdapter
from adapters.cloudops_adapter import CloudOpsAdapter
from adapters.dataops_adapter import DataOpsAdapter
from adapters.secops_adapter import SecOpsAdapter
from adapters.mlops_adapter import MLOpsAdapter
from adapters.finops_adapter import FinOpsAdapter
from graph.build_graph import build_graph
from storage import vector_store

# Domain Adapter registry — mirrors ui/app.py's ADAPTERS dict. Add new
# adapters here (and in ui/app.py) as they're implemented.
DOMAIN_ADAPTERS = {
    "aiops": AIOpsAdapter,
    "cloudops": CloudOpsAdapter,
    "dataops": DataOpsAdapter,
    "secops": SecOpsAdapter,
    "mlops": MLOpsAdapter,
    "finops": FinOpsAdapter,
}


def parse_args():
    parser = argparse.ArgumentParser(description="Run an AgentOps Copilot scenario end-to-end.")
    parser.add_argument(
        "--domain",
        choices=sorted(DOMAIN_ADAPTERS.keys()),
        default="aiops",
        help="Which domain scenario to simulate (default: aiops).",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List available domains and exit.",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    if args.list:
        print("Available domains:")
        for name in sorted(DOMAIN_ADAPTERS.keys()):
            print(f"  - {name}")
        return

    adapter_cls = DOMAIN_ADAPTERS[args.domain]

    print("=" * 70)
    print(f"AgentOps Copilot — {args.domain.upper()} Scenario Demo")
    print("=" * 70)

    print("\n[setup] Seeding knowledge base (ChromaDB)...")
    vector_store.seed_knowledge_base()

    adapter = adapter_cls()
    events = adapter.connect()
    print(f"\n[data] Generated {len(events)} synthetic events from {adapter.name} adapter:")
    for e in events:
        print(f"   - [{e['severity']}] {e['system']}: {e['message']}")

    app = build_graph()

    initial_state = {
        "raw_events": events,
        "domain": adapter.name,
    }

    print("\n[graph] Running pipeline...\n")
    final_state = app.invoke(initial_state)

    print("-" * 70)
    print("RESULTS")
    print("-" * 70)
    print(f"Anomalies detected     : {len(final_state.get('anomalies', []))}")
    print(f"Dependency chain       : {' -> '.join(final_state.get('dependency_chain', []))}")
    print(f"Blast radius           : {final_state.get('blast_radius')}")
    print(f"Risk score             : {final_state.get('risk_score')}")
    print(f"SLA breach probability : {final_state.get('sla_breach_probability')}")
    print(f"Route decision         : {final_state.get('route_decision')} ({final_state.get('route_reason')})")
    print(f"Root cause             : {final_state.get('root_cause', 'N/A (skip_llm path)')}")
    print(f"Recommendations        : {json.dumps(final_state.get('recommendations', []), indent=2)}")
    print(f"Simulation results     : {json.dumps(final_state.get('simulation_results', []), indent=2)}")
    print(f"Outcome confidence     : {final_state.get('outcome_confidence')} ({final_state.get('integrity_flag')})")
    print(f"Governance decision    : {final_state.get('governance_decision')} — {final_state.get('governance_reason')}")
    print(f"Remediation result     : {json.dumps(final_state.get('remediation_result', {}), indent=2)}")
    print("-" * 70)
    print("\nCOPILOT RESPONSE:\n")
    print(final_state.get("copilot_response"))


if __name__ == "__main__":
    main()
