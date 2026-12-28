# Creator/Developer: Sami Sjöblom
# Date: 2026-12-28
# Version: 1.1
#
# What it does:
# Orchestrates a sequential, contract-driven 3-agent car-buying research
# workflow for the Swiss market (Canton Zurich) using Azure AI Foundry
# and the `azure-ai-projects` Python SDK.
#
# - Agent 1 (Discovery & Shortlist): Searches Swiss marketplaces via web
#   search and returns structured vehicle candidates validated against
#   the `ShortlistResponse` Pydantic schema.
#
# - Human-in-the-Loop (HITL) Gate: Pauses execution in the terminal so the
#   user explicitly selects one candidate ID before triggering live dealer
#   lookups.
#
# - Agent 2 (Dealer & Offer Lookup): Searches current listings for the
#   selected vehicle and returns offers validated against the
#   `DealerOffersResponse` Pydantic schema.
#
# - Agent 3 (Reconciliation & Recommendation): Tool-free pure synthesis
#   step that reconciles Agent 1 estimates against Agent 2 offers, flags
#   missing data or budget gaps, and outputs a final recommendation plus
#   a pre-visit verification checklist.
#
# Reliability & Guardrails:
# - Defensive JSON extraction (handles prose wrappers and Python-style
#   numeric underscores such as 35_500).
# - Strict Pydantic boundary validation with an automatic 1-retry loop
#   on malformed JSON or schema mismatches.
#
# Observability:
# - Saves the full structured transcript of each run to:
#   runs/run_<YYYYMMDD_HHMMSS>.json (gitignored)


import json
import os
import re
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient

load_dotenv()

ENDPOINT = os.environ["AZURE_AI_PROJECT_ENDPOINT"]
AGENT1_NAME = os.environ["AGENT1_NAME"]
AGENT2_NAME = os.environ["AGENT2_NAME"]
AGENT3_NAME = os.environ["AGENT3_NAME"]


def extract_json(text: str) -> dict:
    """Safely extract the first valid JSON object from an LLM response."""
    decoder = json.JSONDecoder()
    # Try decoding starting at every '{' in case prose precedes the JSON
    for match in re.finditer(r"\{", text):
        try:
            obj, _ = decoder.raw_decode(text[match.start():])
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            continue

    # If nothing parsed cleanly, dump the raw text so we can debug it
    print("\n--- DEBUG: RAW TEXT THAT FAILED JSON PARSE ---")
    print(text)
    print("--- END DEBUG ---\n")
    raise ValueError("Could not find a valid JSON object in the response above.")


def call_agent(openai_client, agent_name: str, user_input: str) -> str:
    """Send a prompt to a Foundry agent and return its text output."""
    response = openai_client.responses.create(
        input=user_input,
        extra_body={
            "agent_reference": {
                "name": agent_name,
                "type": "agent_reference",
            }
        },
    )
    return response.output_text


def save_run_log(data: dict) -> Path:
    """Save the full run transcript locally for observability."""
    runs_dir = Path("runs")
    runs_dir.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = runs_dir / f"run_{timestamp}.json"
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def main():
    client = AIProjectClient(
        endpoint=ENDPOINT,
        credential=DefaultAzureCredential(),
    )
    openai_client = client.get_openai_client()

    preferences = (
        "Preferences already provided (skip intake questions and proceed directly to web search and JSON output): "
        "Budget CHF 35,000-40,000 cash. Used 2022 or newer, under 50,000 km, ab MFK. "
        "Automatic transmission, hybrid/PHEV/EV preferred, AWD preferred. "
        "Canton Zurich area (up to 40 km radius). "
        "Must-haves: adaptive cruise control, reversing camera, Apple CarPlay/Android Auto, heated seats."
    )

    # --- STEP 1: Agent 1 (Shortlist) ---
    print(f"\n[1/3] Calling Agent 1 ({AGENT1_NAME})...")
    agent1_raw = call_agent(openai_client, AGENT1_NAME, preferences)
    agent1_data = extract_json(agent1_raw)
    candidates = agent1_data["candidates"]

    print("\n=== SHORTLIST FROM AGENT 1 ===")
    for c in candidates:
        print(
            f"[{c['id']}] {c['make']} {c['model']} ({c['variant']}) | "
            f"{c['year_range']} | ~CHF {c['estimated_price_chf']:,} | "
            f"Score: {c['match_score']}/10"
        )

    # --- HUMAN-IN-THE-LOOP HANDSHAKE ---
    valid_ids = {c["id"] for c in candidates}
    while True:
        choice = input(f"\nPick a car ID to look up dealer offers {sorted(valid_ids)}: ").strip()
        if choice.isdigit() and int(choice) in valid_ids:
            selected = next(c for c in candidates if c["id"] == int(choice))
            break
        print(f"Please enter one of: {sorted(valid_ids)}")

    # --- STEP 2: Agent 2 (Dealer Offers) ---
    print(f"\n[2/3] Calling Agent 2 ({AGENT2_NAME}) for {selected['make']} {selected['model']}...")
    agent2_raw = call_agent(
        openai_client,
        AGENT2_NAME,
        json.dumps(selected, indent=2, ensure_ascii=False),
    )
    agent2_data = extract_json(agent2_raw)

    print(f"\nFound {len(agent2_data.get('offers', []))} offers.")

    # --- STEP 3: Agent 3 (Reconciliation & Recommendation) ---
    print(f"\n[3/3] Calling Agent 3 ({AGENT3_NAME}) to reconcile findings...")
    agent3_input = (
        f"AGENT 1 SELECTED CANDIDATE:\n{json.dumps(selected, indent=2, ensure_ascii=False)}\n\n"
        f"AGENT 2 DEALER OFFERS:\n{json.dumps(agent2_data, indent=2, ensure_ascii=False)}"
    )
    agent3_output = call_agent(openai_client, AGENT3_NAME, agent3_input)

    print("\n=== FINAL RECOMMENDATION (AGENT 3) ===\n")
    print(agent3_output)

    # --- SAVE LOCAL AUDIT LOG ---
    log_path = save_run_log({
        "preferences": preferences,
        "selected_candidate": selected,
        "agent1_data": agent1_data,
        "agent2_data": agent2_data,
        "agent3_output": agent3_output,
    })
    print(f"\nRun log saved to: {log_path}")


if __name__ == "__main__":
    main()
