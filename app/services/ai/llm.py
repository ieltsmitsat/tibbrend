"""LLM client: Google Gemini first, OpenAI as an optional fallback. Returns parsed JSON."""

import asyncio
import json
import logging
import re
from typing import Any

from app.core.config import settings

logger = logging.getLogger(__name__)


class LLMError(Exception):
    pass


def parse_json(raw: str) -> dict[str, Any]:
    """Parse a JSON object from model output, tolerating ```json fences and surrounding text."""
    text = raw.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence:
        text = fence.group(1)
    else:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            text = text[start : end + 1]
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("JSON root is not an object")
    return data


class LLMClient:
    def __init__(self) -> None:
        self._gemini: Any = None
        if settings.GEMINI_API_KEY:
            from google import genai

            self._gemini = genai.Client(api_key=settings.GEMINI_API_KEY)

    @property
    def configured(self) -> bool:
        return self._gemini is not None or bool(settings.OPENAI_API_KEY)

    async def generate_json(self, system: str, prompt: str, temperature: float = 0.4) -> dict[str, Any]:
        last_error: Exception | None = None
        if self._gemini is not None:
            from google.genai import types

            config = types.GenerateContentConfig(
                system_instruction=system,
                temperature=temperature,
                response_mime_type="application/json",
            )
            models = [m for m in dict.fromkeys([settings.GEMINI_MODEL, settings.GEMINI_FALLBACK_MODEL]) if m]
            for model in models:
                for attempt in range(2):
                    try:
                        resp = await self._gemini.aio.models.generate_content(
                            model=model, contents=prompt, config=config
                        )
                        if resp and resp.text:
                            return parse_json(resp.text)
                    except Exception as exc:  # noqa: BLE001
                        last_error = exc
                        logger.warning("Gemini %s attempt %d failed: %s", model, attempt + 1, exc)
                        msg = str(exc).lower()
                        if "404" in msg or "not found" in msg:
                            break
                        await asyncio.sleep(1 + attempt)

        if settings.OPENAI_API_KEY:
            try:
                from openai import AsyncOpenAI

                client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
                resp = await client.chat.completions.create(
                    model=settings.OPENAI_MODEL,
                    messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                    temperature=temperature,
                    response_format={"type": "json_object"},
                )
                content = resp.choices[0].message.content or ""
                return parse_json(content)
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                logger.error("OpenAI fallback failed: %s", exc)

        raise LLMError(f"No AI provider succeeded: {last_error}")
