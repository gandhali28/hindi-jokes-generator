from typing import List

from openai import OpenAI


class OpenAIClient:
    def __init__(self, api_key: str):
        self.client = OpenAI(api_key=api_key)

    def chat_json(self, model: str, messages: List[dict], temperature: float = 0) -> str:
        response = self.client.chat.completions.create(
            model=model,
            temperature=temperature,
            response_format={"type": "json_object"},
            messages=messages,
        )
        return response.choices[0].message.content or "{}"

