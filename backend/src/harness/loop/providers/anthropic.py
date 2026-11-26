"""Adaptador del SDK de Anthropic (import perezoso: el extra `anthropic` es opcional)."""

from __future__ import annotations

from .base import ModelResponse, ToolCall


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, model: str):
        try:
            import anthropic
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("instala el extra: uv sync --extra anthropic") from exc
        self.model = model
        self.client = anthropic.Anthropic()

    def complete(self, system: str, messages: list[dict], tools: list[dict]) -> ModelResponse:  # pragma: no cover
        # El bloque estático lleva cache_control: lo que no cambia se cachea entre turnos.
        resp = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            messages=messages,
            tools=[{"name": t["name"], "description": t["description"], "input_schema": t["schema"]} for t in tools],
        )
        text = "".join(b.text for b in resp.content if b.type == "text")
        calls = [ToolCall(b.id, b.name, dict(b.input)) for b in resp.content if b.type == "tool_use"]
        u = resp.usage
        return ModelResponse(
            text=text, tool_calls=calls, stop=resp.stop_reason != "tool_use",
            tokens_in=u.input_tokens, tokens_out=u.output_tokens,
            tokens_cached=getattr(u, "cache_read_input_tokens", 0) or 0,
        )
