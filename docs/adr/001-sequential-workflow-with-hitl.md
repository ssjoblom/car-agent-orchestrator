# ADR-001: Sequential Workflow with Human-in-the-Loop Over Free-Form Multi-Agent Chat

## Status
Accepted

## Context
The car-buying workflow spans three distinct tasks: shortlisting candidates, searching live Swiss dealer offers, and reconciling expectations against market reality. On Azure AI Foundry, the built-in Web Search tool cannot be combined with strict JSON Schema mode on the same agent call.

## Decision
1. Use a **deterministic sequential orchestrator** (orchestrator.py) rather than free-form autonomous agent-to-agent chat.
2. Insert an explicit **human-in-the-loop (HITL)** checkpoint after Agent 1 so the user selects a single candidate before Agent 2 runs web searches.
3. Enforce **contract-driven handoffs** using Pydantic models (ShortlistResponse, DealerOffersResponse) with defensive JSON extraction and a single retry loop.
4. Keep Agent 3 **tool-free** (pure synthesis) to reduce hallucination risk and force reconciliation strictly over the two validated JSON inputs.

## Consequences
- **Pros:** Predictable cost and latency (Agent 2 only searches one chosen car), auditable run logs (uns/), and clean failure boundaries when an LLM emits malformed JSON.
- **Cons:** Less flexible for exploratory back-and-forth compared to open-ended chat; requires a thin Python wrapper outside Foundry.
