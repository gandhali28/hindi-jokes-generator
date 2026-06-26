import json
import urllib.request
from typing import Dict

from jokes_pipeline.utils.json_parse import parse_json_object


class SarvamClient:
    def __init__(self, api_key: str, api_url: str, timeout_seconds: int = 60):
        self.api_key = api_key
        self.api_url = api_url
        self.timeout_seconds = timeout_seconds

    def chat_json(self, model: str, system_prompt: str, user_payload: Dict, temperature: float = 0.6) -> Dict:
        body = {
            "model": model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
            ],
        }

        req = urllib.request.Request(
            url=self.api_url,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        with urllib.request.urlopen(req, timeout=self.timeout_seconds) as response:
            raw_response = response.read().decode("utf-8")

        response_json = json.loads(raw_response)
        content = (
            response_json.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "{}")
        )
        return parse_json_object(content)

