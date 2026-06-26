import re
from datetime import datetime
from urllib.parse import urlparse

from jokes_pipeline.clients.firecrawl_client import FirecrawlClient


def normalize_search_results(results):
    if hasattr(results, "web") and results.web:
        return [{"title": (item.title or ""), "url": (item.url or "")} for item in results.web]
    if isinstance(results, dict):
        items = results.get("data") or results.get("web") or []
        return [{"title": item.get("title", ""), "url": item.get("url", "")} for item in items if isinstance(item, dict)]
    return []


def extract_candidates_from_markdown(markdown_text, min_len=20, max_len=400):
    lines = [line.strip() for line in markdown_text.split("\n")]
    candidates = []
    seen = set()
    noise_terms = ("cookie", "privacy", "terms", "subscribe", "advert", "sign up", "log in")

    for line in lines:
        low = line.lower()
        if len(line) < min_len or len(line) > max_len:
            continue
        if any(term in low for term in noise_terms):
            continue
        if re.search(r"^\W*$", line):
            continue
        dedupe_key = re.sub(r"\s+", " ", low)
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        candidates.append(line)
    return candidates


def build_payload(category, title, url, markdown_text):
    doc_id = "doc_001"
    source_domain = urlparse(url).netloc
    extracted_candidates = extract_candidates_from_markdown(markdown_text)

    payload = {
        "request": {
            "category": category,
            "search_criteria": "general",
            "created_at_utc": datetime.utcnow().isoformat() + "Z",
        },
        "documents": [
            {
                "doc_id": doc_id,
                "url": url,
                "title": title,
                "source": source_domain,
                "raw_markdown": markdown_text,
            }
        ],
        "candidates": [
            {
                "candidate_id": f"cand_{idx:04d}",
                "doc_id": doc_id,
                "text": text,
                "char_len": len(text),
            }
            for idx, text in enumerate(extracted_candidates, start=1)
        ],
    }
    return payload


def run_firecrawl_collection(api_key: str, category: str):
    client = FirecrawlClient(api_key=api_key)
    query = f"{category} jokes site:daily-joke.com OR site:pun.me"
    search_results = client.search(query=query, limit=3)
    documents = normalize_search_results(search_results)
    return documents, client

