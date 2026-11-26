"""Proveedor determinista para tests y evals: reproduce un guion de respuestas."""

from __future__ import annotations

from ... import tokens
from .base import ModelResponse


class FakeProvider:
    name = "fake"

    def __init__(self, script: list[ModelResponse]):
        self.script = list(script)
        self.calls: list[dict] = []

    def complete(self, system: str, messages: list[dict], tools: list[dict]) -> ModelResponse:
        self.calls.append({"system": system, "messages": messages, "tools": tools})
        prompt_tokens = tokens.count(system) + sum(tokens.count(str(m.get("content", ""))) for m in messages)
        if not self.script:
            return ModelResponse(text="(fin del guion)", stop=True, tokens_in=prompt_tokens, tokens_out=3)
        resp = self.script.pop(0)
        resp.tokens_in = resp.tokens_in or prompt_tokens
        resp.tokens_out = resp.tokens_out or tokens.count(resp.text) + 8 * len(resp.tool_calls)
        # Lo estático (system) cuenta como cacheado a partir de la 2.ª llamada.
        if len(self.calls) > 1:
            resp.tokens_cached = tokens.count(system)
        return resp
