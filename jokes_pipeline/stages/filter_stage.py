from typing import Dict, List, Tuple

from jokes_pipeline.clients.openai_client import OpenAIClient
from jokes_pipeline.utils.json_parse import parse_json_object


MODEL_NAME = "gpt-4o-mini"


def batch_candidates(candidates: List[Dict], max_calls: int = 3, max_chars_per_call: int = 18000) -> Tuple[List[List[Dict]], int]:
    max_calls = max(1, min(max_calls, 3))
    batches: List[List[Dict]] = [[] for _ in range(max_calls)]
    usage = [0] * max_calls
    dropped = 0

    sorted_candidates = sorted(candidates, key=lambda c: c.get("char_len", 0), reverse=True)
    for cand in sorted_candidates:
        text_len = len(cand.get("text", ""))
        placed = False
        for idx in sorted(range(max_calls), key=lambda i: usage[i]):
            if usage[idx] + text_len <= max_chars_per_call:
                batches[idx].append(cand)
                usage[idx] += text_len
                placed = True
                break
        if not placed:
            dropped += 1
    return [b for b in batches if b], dropped


def llm_filter_batch(client: OpenAIClient, model: str, category: str, batch: List[Dict]) -> List[Dict]:
    system_prompt = (
        "You are a joke filter system. Your job is to filter out incomplete jokes and keep only complete jokes. "
        "Keep only complete jokes. Do not include jokes with incomplete text. "
        "Reject navigation text, boilerplate, fragments, or non-jokes. "
        "Do not invent missing punchlines. "
        "Return only valid JSON."
    )
    user_payload = {
        "category": category,
        "candidates": [{"candidate_id": c["candidate_id"], "text": c["text"]} for c in batch],
        "output_format": {"results": [{"candidate_id": "string", "accepted": True, "cleaned_joke": "string", "reason": "short reason"}]},
    }
    retry_prompt = "Return strict JSON only. Do not add markdown, comments, or extra text. Use double quotes for all keys and strings."

    for attempt in range(2):
        messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": __import__("json").dumps(user_payload, ensure_ascii=False)}]
        if attempt == 1:
            messages.append({"role": "user", "content": retry_prompt})
        raw_content = client.chat_json(model=model, messages=messages, temperature=0)
        parsed = parse_json_object(raw_content)
        if parsed:
            results = parsed.get("results", [])
            return results if isinstance(results, list) else []
    return []


def filter_with_llm(payload: Dict, api_key: str, category: str, model: str, max_calls: int) -> Dict:
    client = OpenAIClient(api_key=api_key)
    candidates = payload.get("candidates", [])
    batches, dropped_count = batch_candidates(candidates, max_calls=max_calls)
    accepted_map = {}
    llm_calls_used = 0

    for batch in batches:
        llm_calls_used += 1
        results = llm_filter_batch(client=client, model=model, category=category, batch=batch)
        for item in results:
            cid = item.get("candidate_id")
            if cid:
                accepted_map[cid] = {
                    "accepted": bool(item.get("accepted", False)),
                    "cleaned_joke": (item.get("cleaned_joke") or "").strip(),
                    "reason": item.get("reason", ""),
                }

    final_jokes = []
    for cand in candidates:
        cid = cand["candidate_id"]
        decision = accepted_map.get(cid)
        if decision and decision["accepted"] and decision["cleaned_joke"]:
            final_jokes.append({"candidate_id": cid, "doc_id": cand["doc_id"], "text": decision["cleaned_joke"], "source_text": cand["text"], "reason": decision["reason"]})

    return {
        "model": model,
        "llm_calls_used": llm_calls_used,
        "max_llm_calls_allowed": max(1, min(max_calls, 3)),
        "dropped_before_llm_due_to_budget": dropped_count,
        "total_candidates": len(candidates),
        "accepted_count": len(final_jokes),
        "jokes": final_jokes,
    }

