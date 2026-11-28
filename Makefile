# AgentOps Copilot — common developer commands.
# Usage: make <target>

.PHONY: help install install-dev ollama-pull test demo ui lint format clean reset-db

help:
	@echo "Available targets:"
	@echo "  install       Install project dependencies into the current environment"
	@echo "  install-dev   Install dependencies + dev tools (pytest, black, ruff)"
	@echo "  ollama-pull   Pull the required local Ollama models (run once)"
	@echo "  test          Run the smoke test suite"
	@echo "  demo          Run the CLI end-to-end demo (scripts/run_demo.py)"
	@echo "  ui            Launch the Streamlit Copilot UI"
	@echo "  lint          Run ruff lint checks"
	@echo "  format        Auto-format code with black"
	@echo "  reset-db      Delete local SQLite + ChromaDB data (fresh start)"
	@echo "  clean         Remove __pycache__ and build artifacts"

install:
	pip install -r requirements.txt

install-dev:
	pip install -e ".[dev]"

ollama-pull:
	ollama pull llama3.2:1b
	ollama pull llama3.1:8b
	ollama pull nomic-embed-text

test:
	python -m pytest tests/ -v

demo:
	python scripts/run_demo.py

ui:
	streamlit run ui/app.py

lint:
	ruff check .

format:
	black .

reset-db:
	rm -rf storage/db
	mkdir -p storage/db
	@echo "Local SQLite + ChromaDB data cleared."

clean:
	find . -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete
	rm -rf .pytest_cache build dist *.egg-info
