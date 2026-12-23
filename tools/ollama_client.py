"""Local LLM client backed by Ollama (Qwen3:4B).

TRUSTLENS AI is privacy-first: all LLM calls go to a locally hosted Ollama
instance, so sensitive job documents never leave the user's machine.

Qwen3 emits reasoning inside <|...|> style "think" blocks and can occasionally
return an empty response when the token budget is exhausted during thinking.
The client retries on empty output and strips think blocks before parsing.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any

import ollama


class OllamaClient:
    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "qwen3:4b",
        temperature: float = 0.2,
        num_predict: int = 512,
        timeout: float = 60.0,
        max_retries: int = 2,
    ) -> None:
        self.base_url = base_url
        self.model = model
        self.temperature = temperature
        self.num_predict = num_predict
        self.timeout = timeout
        self.max_retries = max_retries
        self._client = ollama.Client(host=base_url, timeout=timeout)

    def is_available(self) -> bool:
        """Return True if the Ollama server is reachable and the model exists."""
        try:
            models = self._client.list().get("models", [])
            return any(m.get("model", "").startswith(self.model) for m in models)
        except Exception:
            return False

    def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float | None = None,
        num_predict: int | None = None,
    ) -> str:
        """Send a chat completion request and return the raw text response."""
        options: dict[str, Any] = {
            "temperature": temperature if temperature is not None else self.temperature,
            "num_predict": num_predict if num_predict is not None else self.num_predict,
        }

        last_text = ""
        for attempt in range(self.max_retries):
            try:
                response = self._client.chat(
                    model=self.model,
                    messages=messages,
                    options=options,
                )
                last_text = self._strip_think(response["message"]["content"])
                if last_text.strip():
                    return last_text
            except Exception:
                pass
            time.sleep(1.5 * (attempt + 1))
        return last_text

    @staticmethod
    def _strip_think(text: str) -> str:
        """Remove Qwen3-style think blocks so downstream JSON parsing works."""
        text = re.sub(r"\[think\].*?\[/think\]", "", text, flags=re.DOTALL)
        text = re.sub(r"<|begin_of_thought|>.*?<|end_of_thought|>", "", text, flags=re.DOTALL)
        text = re.sub(r"\u2329.*?\u232a", "", text, flags=re.DOTALL)
        return text.strip()

    def extract_json(self, prompt: str, system: str | None = None) -> dict[str, Any]:
        """Ask the model for a JSON object and parse it safely (regex fallback)."""
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        text = self.chat(messages)
        return self._parse_json(text)

    @staticmethod
    def _parse_json(text: str) -> dict[str, Any]:
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass
        return {"_parse_error": True, "_raw": text[:500]}
