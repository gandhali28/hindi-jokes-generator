import asyncio
import random
import urllib.error
from datetime import datetime
from typing import Any, Dict, List

from jokes_pipeline.clients.sarvam_client import SarvamClient
from jokes_pipeline.utils.retry import async_sleep_backoff

MODEL_NAME = "sarvam-105b"
MAX_CONCURRENCY = 5
REQUEST_TIMEOUT_SECONDS = 60
MAX_RETRIES = 3


def load_input_jokes(path: str) -> List[Dict[str, Any]]:
    import json

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict) and isinstance(data.get("jokes"), list):
        return data["jokes"]
    if isinstance(data, list):
        return data
    return []


def build_user_payload(joke_item: Dict[str, Any]) -> Dict[str, Any]:
    source_id = joke_item.get("candidate_id") or joke_item.get("id") or "unknown"
    source_text = joke_item.get("text") or joke_item.get("source_text") or ""
    return {
        "task": "style_and_hindi_joke_generation",
        "input_joke": {"source_id": source_id, "text": source_text},
        "output_schema": {
            "source_id": "string",
            "style": {"type": "one_liner|wordplay|situational|sarcasm|story|other", "tone": "clean|light|playful|dry|other", "structure": "setup_punchline|question_answer|narrative|other"},
            "hindi_joke": "string",
        },
    }


def process_joke(client: SarvamClient, joke_item: Dict[str, Any]) -> Dict[str, Any]:
    user_payload = build_user_payload(joke_item)
    system_prompt = """
You are an expert cross-cultural joke writer.

Task:
Read an English joke and create ONE brand-new joke for Indian audiences in Hindi language.

Important:
- Do NOT translate the original joke.
- Infer the humor style (sarcasm, irony, misdirection, one-liner, exaggeration, etc.)
- Create a fresh original joke in similar style.
- Make it funny, concise, and natural.

SCRIPT RULES (highest priority):
1. Output must contain ZERO English alphabet letters (A-Z, a-z).
2. Use ONLY Devanagari script.
3. Convert any modern words into Devanagari transliteration if needed.
   Examples:
   बॉस, मीटिंग, मोबाइल, वाई-फाई

OUTPUT RULES:
- Return ONLY valid JSON.
"""
    retry_prompt = "Return only valid JSON. Regenerate a new Hindi joke now."

    source_id = joke_item.get("candidate_id") or joke_item.get("id") or "unknown"
    hindi_joke = ""
    style: Dict[str, Any] = {}

    for attempt in range(3):
        active_prompt = system_prompt if attempt == 0 else f"{system_prompt} {retry_prompt}"
        parsed = client.chat_json(model=MODEL_NAME, system_prompt=active_prompt, user_payload=user_payload, temperature=0.6)
        parsed_source_id = parsed.get("source_id")
        if parsed_source_id:
            source_id = parsed_source_id
        candidate_joke = (parsed.get("hindi_joke") or "").strip()
        parsed_style = parsed.get("style") if isinstance(parsed.get("style"), dict) else {}
        if parsed_style:
            style = parsed_style
        if candidate_joke:
            hindi_joke = candidate_joke
            break
        if not hindi_joke:
            hindi_joke = candidate_joke

    return {
        "source_id": source_id,
        "source_text": joke_item.get("text") or joke_item.get("source_text") or "",
        "style": {
            "type": style.get("type", "other"),
            "tone": style.get("tone", "other"),
            "structure": style.get("structure", "other"),
        },
        "hindi_joke": hindi_joke,
    }


def build_error_result(joke_item: Dict[str, Any], reason: str) -> Dict[str, Any]:
    return {
        "source_id": joke_item.get("candidate_id") or joke_item.get("id") or "unknown",
        "source_text": joke_item.get("text") or joke_item.get("source_text") or "",
        "reason": reason,
        "style": {"type": "other", "tone": "other", "structure": "other"},
        "hindi_joke": "",
    }


async def process_joke_with_retry(semaphore: asyncio.Semaphore, client: SarvamClient, joke_item: Dict[str, Any], idx: int, total: int) -> Dict[str, Any]:
    async with semaphore:
        last_error = "generation_failed"
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                print(f"Processing joke {idx}/{total} (attempt {attempt}/{MAX_RETRIES})...")
                result = await asyncio.to_thread(process_joke, client, joke_item)
                if result.get("hindi_joke"):
                    return result
                last_error = "generation_failed"
            except urllib.error.HTTPError as exc:
                err_body = ""
                try:
                    err_body = exc.read().decode("utf-8")
                except Exception:  # noqa: BLE001
                    err_body = str(exc)
                last_error = f"processing_error: http_{exc.code}: {err_body}"
            except urllib.error.URLError as exc:
                last_error = f"processing_error: url_error: {str(exc)}"
            except TimeoutError as exc:
                last_error = f"processing_error: timeout: {str(exc)}"
            except Exception as exc:  # noqa: BLE001
                last_error = f"processing_error: {str(exc)}"
            if attempt < MAX_RETRIES:
                await async_sleep_backoff(attempt)
        return build_error_result(joke_item, last_error)


async def process_all_jokes_async(client: SarvamClient, jokes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    semaphore = asyncio.Semaphore(MAX_CONCURRENCY)
    tasks = [process_joke_with_retry(semaphore=semaphore, client=client, joke_item=joke_item, idx=idx, total=len(jokes)) for idx, joke_item in enumerate(jokes, start=1)]
    return await asyncio.gather(*tasks)


def run_generation(input_file: str, api_key: str, api_url: str, max_jokes: int = 0) -> Dict[str, Any]:
    jokes = load_input_jokes(input_file)
    if not jokes:
        raise ValueError("No jokes found in input file.")
    if max_jokes and max_jokes > 0:
        jokes = jokes[:max_jokes]

    client = SarvamClient(api_key=api_key, api_url=api_url, timeout_seconds=REQUEST_TIMEOUT_SECONDS)
    results = asyncio.run(process_all_jokes_async(client, jokes))
    generated, rejected = [], []
    for result in results:
        if result.get("hindi_joke"):
            generated.append(
                {
                    "source_id": result.get("source_id", "unknown"),
                    "source_text": result.get("source_text", ""),
                    "style": result.get("style", {"type": "other", "tone": "other", "structure": "other"}),
                    "hindi_joke": result["hindi_joke"],
                }
            )
        else:
            rejected.append(
                {
                    "source_id": result.get("source_id", "unknown"),
                    "source_text": result.get("source_text", ""),
                    "reason": result.get("reason", "generation_failed"),
                    "style": result.get("style", {"type": "other", "tone": "other", "structure": "other"}),
                }
            )
    return {
        "model": MODEL_NAME,
        "created_at_utc": datetime.utcnow().isoformat() + "Z",
        "input_file": input_file,
        "total_input_jokes": len(jokes),
        "generated_count": len(generated),
        "rejected_count": len(rejected),
        "generated": generated,
        "rejected": rejected,
    }

