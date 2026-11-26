from __future__ import annotations

from ...config import Config
from .base import ModelResponse, Provider, ToolCall
from .fake import FakeProvider

__all__ = ["ModelResponse", "Provider", "ToolCall", "FakeProvider", "get_provider"]


def get_provider(cfg: Config) -> Provider:
    if cfg.provider.name == "fake":
        return FakeProvider([])
    if cfg.provider.name == "anthropic":
        from .anthropic import AnthropicProvider

        return AnthropicProvider(cfg.provider.model)
    raise ValueError(f"proveedor desconocido: {cfg.provider.name}")
