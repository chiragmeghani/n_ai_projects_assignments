from __future__ import annotations

import json
import os

try:
    from groq import AsyncGroq
except ImportError:
    AsyncGroq = None  # type: ignore[assignment]


class GroqReviewer:
    """Real async reviewer, replaced by local callables during pytest."""

    def __init__(self, role: str, api_key: str | None = None) -> None:
        key = api_key or os.getenv("GROQ_API_KEY")
        if not key:
            raise ValueError("GROQ_API_KEY is required to call Groq.")
        if AsyncGroq is None:
            raise ImportError("Install groq before running the application.")
        self.role = role
        self.client = AsyncGroq(api_key=key)

    async def __call__(self, payload: dict) -> dict:
        response = await self.client.chat.completions.create(
            model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
            messages=[{"role": "user", "content": json.dumps(payload)}],
            response_format={"type": "json_object"},
        )
        return json.loads(response.choices[0].message.content)
