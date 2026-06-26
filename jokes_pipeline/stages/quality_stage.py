import json
import os
from datetime import datetime
from typing import Any, Dict, List

from jokes_pipeline.clients.openai_client import OpenAIClient
from jokes_pipeline.utils.json_parse import parse_json_object

MODEL_NAME = "gpt-4o-mini"
INPUT_FILE = "hindi_jokes_checked.json"
OUTPUT_FILE = "final_jokes_scored.json"


def load_corrected_jokes(path: str) -> List[Dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict) and isinstance(data.get("corrected_jokes"), list):
        return data["corrected_jokes"]
    if isinstance(data, list):
        return data
    return []


def score_one_joke(client: OpenAIClient, joke_item: Dict[str, Any]) -> Dict[str, Any]:
    source_id = joke_item.get("source_id", "unknown")
    joke_text = (joke_item.get("corrected_devanagari_joke") or joke_item.get("original_hindi_joke") or "").strip()
    system_prompt = (
        "You are a strict Hindi joke quality evaluator. "
        "Score joke quality using this rubric: humor_impact(0-3), clarity_readability(0-2), "
        "natural_hindi_tone(0-2), originality(0-2), punchline_effectiveness(0-1). "
        "Total score must be integer from 1 to 10. "
        "Return only valid JSON."
    )
    user_payload = {
        "source_id": source_id,
        "joke_text": joke_text,
        "output_schema": {
            "source_id": "string",
            "scores": {
                "humor_impact": 0,
                "clarity_readability": 0,
                "natural_hindi_tone": 0,
                "originality": 0,
                "punchline_effectiveness": 0,
            },
            "overall_score": 0,
            "reason": "short reason in Hindi or English",
        },
    }
    raw = client.chat_json(
        model=MODEL_NAME,
        temperature=0,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
        ],
    )
    parsed = parse_json_object(raw)

    scores = parsed.get("scores") if isinstance(parsed.get("scores"), dict) else {}
    overall = parsed.get("overall_score", 0)
    try:
        overall = int(overall)
    except (TypeError, ValueError):
        overall = 0
    overall = max(1, min(10, overall)) if overall else 1

    return {
        "source_id": parsed.get("source_id") or source_id,
        "source_text": joke_item.get("source_text", ""),
        "style": joke_item.get("style", {"type": "other", "tone": "other", "structure": "other"}),
        "corrected_devanagari_joke": joke_text,
        "scores": {
            "humor_impact": int(scores.get("humor_impact", 0) or 0),
            "clarity_readability": int(scores.get("clarity_readability", 0) or 0),
            "natural_hindi_tone": int(scores.get("natural_hindi_tone", 0) or 0),
            "originality": int(scores.get("originality", 0) or 0),
            "punchline_effectiveness": int(scores.get("punchline_effectiveness", 0) or 0),
        },
        "overall_score": overall,
        "reason": parsed.get("reason", ""),
    }


def run_quality_check(api_key: str, threshold: int = 8, max_jokes: int = 0) -> Dict[str, Any]:
    threshold = max(1, min(10, threshold))
    if not os.path.exists(INPUT_FILE):
        raise FileNotFoundError(f"Input file not found: {INPUT_FILE}")
    jokes = load_corrected_jokes(INPUT_FILE)
    if not jokes:
        raise ValueError("No corrected jokes found in input.")
    if max_jokes and max_jokes > 0:
        jokes = jokes[:max_jokes]

    client = OpenAIClient(api_key=api_key)
    accepted: List[Dict[str, Any]] = []
    rejected: List[Dict[str, Any]] = []
    for joke_item in jokes:
        try:
            scored = score_one_joke(client, joke_item)
        except Exception as exc:  # noqa: BLE001
            scored = {
                "source_id": joke_item.get("source_id", "unknown"),
                "source_text": joke_item.get("source_text", ""),
                "style": joke_item.get("style", {"type": "other", "tone": "other", "structure": "other"}),
                "corrected_devanagari_joke": joke_item.get("corrected_devanagari_joke", ""),
                "scores": {
                    "humor_impact": 0,
                    "clarity_readability": 0,
                    "natural_hindi_tone": 0,
                    "originality": 0,
                    "punchline_effectiveness": 0,
                },
                "overall_score": 1,
                "reason": f"scoring_error: {str(exc)}",
            }
        if scored["overall_score"] >= threshold:
            accepted.append(scored)
        else:
            rejected.append(scored)

    return {
        "model": MODEL_NAME,
        "created_at_utc": datetime.utcnow().isoformat() + "Z",
        "input_file": INPUT_FILE,
        "total_input_jokes": len(jokes),
        "threshold": threshold,
        "accepted_count": len(accepted),
        "rejected_count": len(rejected),
        "accepted": accepted,
        "rejected": rejected,
    }

