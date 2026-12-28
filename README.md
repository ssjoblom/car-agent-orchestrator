# Car Agent Orchestrator (Azure AI Foundry)

A lightweight, contract-driven **3-agent workflow** built with **Azure AI Foundry** and the **zure-ai-projects Python SDK**. It demonstrates how to move from standalone no-code agents to a validated, observable, human-in-the-loop orchestration pipeline.

## Architecture

```mermaid
flowchart LR
    U[User Preferences] --> A1[Agent 1: Shortlist<br/>Web Search]
    A1 -->|Pydantic + Retry| H{Human-in-the-Loop<br/>Pick Car ID}
    H --> A2[Agent 2: Dealer Offers<br/>Web Search]
    A2 -->|Pydantic + Retry| A3[Agent 3: Reconciliation<br/>No Tools / Pure Synthesis]
    H --> A3
    A3 --> R[Final Recommendation<br/>+ Verification Checklist]
    A3 -.-> L[(runs/*.json Audit Log)]
```
    
## Key Engineering Patterns
- **Sequential Orchestration + HITL Gate:** Prevents unnecessary dealer searches until the user explicitly selects a candidate.
- **Strict Boundary Contracts:** Validates agent JSON outputs with **Pydantic** (ShortlistResponse, DealerOffersResponse), sanitizes common LLM quirks (e.g., numeric underscores), and retries once on failure.
- **Tool/Schema Separation:** Works around Azure AI Foundry's Web Search + strict JSON Schema limitation by parsing/validating at the orchestrator boundary.
- **Local Observability:** Writes structured run transcripts to 
uns/ (gitignored).

## Quickstart

1. **Create a virtual environment and install dependencies:**
   \\\powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install azure-ai-projects azure-identity python-dotenv pydantic
   \\\
2. **Authenticate with Azure:**
   \\\powershell
   az login
   \\\
3. **Configure environment variables:**
   Copy .env.example to .env and fill in your Azure AI Foundry project endpoint and agent names.
4. **Run the orchestrator:**
   \\\powershell
   python orchestrator.py
   \\\

## Architecture Decisions
- [ADR-001: Sequential Workflow with Human-in-the-Loop](docs/adr/001-sequential-workflow-with-hitl.md)
