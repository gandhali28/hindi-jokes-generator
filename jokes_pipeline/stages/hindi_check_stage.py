import json
import os
import urllib.error
from datetime import datetime
from typing import Any, Dict, List

from jokes_pipeline.clients.sarvam_client import SarvamClient

MODEL_NAME = "sarvam-105b"
INPUT_FILE = "hindi_jokes_output.json"
OUTPUT_FILE = "hindi_jokes_checked.json"


def load_generated_jokes(path: str) -> List[Dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict) and isinstance(data.get("generated"), list):
        return data["generated"]
    if isinstance(data, list):
        return data
    return []


def normalize_changes(changes: Any) -> List[str]:
    if isinstance(changes, list):
        return [str(c).strip() for c in changes if str(c).strip()]
    if isinstance(changes, str) and changes.strip():
        return [changes.strip()]
    return []


def correct_one_joke(client: SarvamClient, joke_item: Dict[str, Any]) -> Dict[str, Any]:
    source_id = joke_item.get("source_id", "unknown")
    original_joke = (joke_item.get("hindi_joke") or "").strip()
    system_prompt = (
        "You are a Hindi language editor for jokes."
        "Your only job is to improve script and grammar. "
        "Fix spelling, punctuation, wording, and grammar mistakes. "
        "Do not change the joke intent or punchline meaning. "
        "Return only valid JSON."
    )
    user_payload = {
        "task": "hindi_script_and_grammar_correction",
        "source_id": source_id,
        "input_joke": original_joke,
        "output_schema": {
            "source_id": "string",
            "corrected_devanagari_joke": "string",
            "changes_made": ["script_conversion|spelling|punctuation|grammar|wording"],
            "grammar_notes": "short Hindi note",
        },
    }

    parsed = client.chat_json(model=MODEL_NAME, system_prompt=system_prompt, user_payload=user_payload, temperature=0.2)
    corrected = (parsed.get("corrected_devanagari_joke") or "").strip() or original_joke
    return {
        "source_id": parsed.get("source_id") or source_id,
        "source_text": joke_item.get("source_text", ""),
        "style": joke_item.get("style", {"type": "other", "tone": "other", "structure": "other"}),
        "original_hindi_joke": original_joke,
        "corrected_devanagari_joke": corrected,
        "changes_made": normalize_changes(parsed.get("changes_made")),
        "grammar_notes": parsed.get("grammar_notes", ""),
    }


def run_checker(api_key: str, api_url: str, max_jokes: int = 0) -> Dict[str, Any]:
    if not os.path.exists(INPUT_FILE):
        raise FileNotFoundError(f"Input file not found: {INPUT_FILE}")
    jokes = load_generated_jokes(INPUT_FILE)
    if not jokes:
        raise ValueError("No generated jokes found in input.")
    if max_jokes and max_jokes > 0:
        jokes = jokes[:max_jokes]

    client = SarvamClient(api_key=api_key, api_url=api_url, timeout_seconds=60)
    corrected_jokes: List[Dict[str, Any]] = []
    for joke_item in jokes:
        try:
            corrected = correct_one_joke(client, joke_item)
        except urllib.error.HTTPError as exc:
            err_body = ""
            try:
                err_body = exc.read().decode("utf-8")
            except Exception:  # noqa: BLE001
                err_body = str(exc)
            corrected = {
                "source_id": joke_item.get("source_id", "unknown"),
                "source_text": joke_item.get("source_text", ""),
                "style": joke_item.get("style", {"type": "other", "tone": "other", "structure": "other"}),
                "original_hindi_joke": joke_item.get("hindi_joke", ""),
                "corrected_devanagari_joke": joke_item.get("hindi_joke", ""),
                "changes_made": ["processing_error"],
                "grammar_notes": f"http_{exc.code}: {err_body}",
            }
        except Exception as exc:  # noqa: BLE001
            corrected = {
                "source_id": joke_item.get("source_id", "unknown"),
                "source_text": joke_item.get("source_text", ""),
                "style": joke_item.get("style", {"type": "other", "tone": "other", "structure": "other"}),
                "original_hindi_joke": joke_item.get("hindi_joke", ""),
                "corrected_devanagari_joke": joke_item.get("hindi_joke", ""),
                "changes_made": ["processing_error"],
                "grammar_notes": str(exc),
            }
        corrected_jokes.append(corrected)

    return {
        "model": MODEL_NAME,
        "created_at_utc": datetime.utcnow().isoformat() + "Z",
        "input_file": INPUT_FILE,
        "total_input_jokes": len(jokes),
        "corrected_count": len(corrected_jokes),
        "corrected_jokes": corrected_jokes,
    }

