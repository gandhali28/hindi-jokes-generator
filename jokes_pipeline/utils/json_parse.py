import json
import re
from typing import Any, Dict


def parse_json_object(raw_text: Any) -> Dict:
    """Parse JSON object with fallback extraction from wrapped text."""
    if not isinstance(raw_text, str):
        return {}

    try:
        data = json.loads(raw_text)
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, TypeError):
        pass

    match = re.search(r"\{.*\}", raw_text, re.DOTALL)
    if not match:
        return {}

    try:
        data = json.loads(match.group(0))
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, TypeError):
        return {}

