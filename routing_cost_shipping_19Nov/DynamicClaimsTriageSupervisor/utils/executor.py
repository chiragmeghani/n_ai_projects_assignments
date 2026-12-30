from __future__ import annotations

import json
import os

try:
    from groq import Groq
except ImportError:
    Groq = None  # type: ignore[assignment]


class GroqClaimsSpecialist:
    """Real specialist executor, unused by deterministic routing tests."""

    def __init__(self, specialist_id: str, api_key: str | None = None) -> None:
        key = api_key or os.getenv("GROQ_API_KEY")
        if not key:
            raise ValueError("GROQ_API_KEY is required to call Groq.")
        if Groq is None:
            raise ImportError("Install groq before running the application.")
        self.specialist_id = specialist_id
        self.client = Groq(api_key=key)

    def run(self, claim: dict, requirement: str) -> dict:
        response = self.client.chat.completions.create(
            model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
            messages=[{"role": "user", "content": json.dumps({"claim": claim, "requirement": requirement})}],
            response_format={"type": "json_object"},
        )
        return json.loads(response.choices[0].message.content)
