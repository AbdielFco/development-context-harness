"""Compactación (solo modo conversacional). Resumir con pérdida; conservar decisiones y estado.

El resumen lo produce un `summarize` inyectado (LLM o determinista). Se garantiza por código
que las decisiones y el estado actual NO se pierden, aunque el resumen sea malo.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from .. import tokens


@dataclass
class Message:
    role: str
    content: str
    kind: str = "chat"        # chat | tool_output | decision | state
    pinned: bool = False


def needs_compaction(messages: list[Message], window: int, trigger: float) -> bool:
    return sum(tokens.count(m.content) for m in messages) >= window * trigger


def compact(
    messages: list[Message],
    summarize: Callable[[list[Message]], str],
    keep_last: int = 4,
) -> list[Message]:
    """Poda salidas de herramientas viejas, resume el resto y re-adjunta decisiones/estado literales."""
    if len(messages) <= keep_last:
        return messages
    old, recent = messages[:-keep_last], messages[-keep_last:]
    pinned = [m for m in old if m.pinned or m.kind in ("decision", "state")]
    summarizable = [m for m in old if m not in pinned and m.kind != "tool_output"]
    summary = summarize(summarizable) if summarizable else ""
    out: list[Message] = []
    if summary:
        out.append(Message("system", f"[resumen de turnos previos]\n{summary}", kind="chat"))
    out.extend(pinned)
    out.extend(recent)
    return out
