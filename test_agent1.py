import json
import os
import re
from dotenv import load_dotenv
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient

load_dotenv()

ENDPOINT = os.environ["AZURE_AI_PROJECT_ENDPOINT"]
AGENT1_NAME = os.environ["AGENT1_NAME"]

def extract_json(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError(f"No JSON object found in response:\n{text}")
    return json.loads(match.group(0))

def main():
    client = AIProjectClient(
        endpoint=ENDPOINT,
        credential=DefaultAzureCredential(),
    )
    openai_client = client.get_openai_client()

    user_prompt = (
        "Preferences already provided (skip intake questions and proceed directly to web search and JSON output): "
        "Budget CHF 35,000-40,000 cash. Used 2022 or newer, under 50,000 km, ab MFK. "
        "Automatic transmission, hybrid/PHEV/EV preferred, AWD preferred. "
        "Canton Zurich area (up to 40 km radius). "
        "Must-haves: adaptive cruise control, reversing camera, Apple CarPlay/Android Auto, heated seats."
    )

    response = openai_client.responses.create(
        input=user_prompt,
        extra_body={
            "agent_reference": {
                "name": AGENT1_NAME,
                "type": "agent_reference",
            }
        },
    )

    print("STATUS:", getattr(response, "status", None))
    print("OUTPUT_TEXT:", repr(getattr(response, "output_text", None)))
    print("OUTPUT_ITEMS:")
    for item in getattr(response, "output", []):
        print(" -", type(item).__name__, getattr(item, "type", None), item)

if __name__ == "__main__":
    main()
