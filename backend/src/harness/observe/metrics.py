"""Métricas por corrida y señales de reinicio de sesión (implementacion.md: «cambio de sesión»)."""

from __future__ import annotations

from dataclasses import asdict, dataclass

# Precios de ejemplo por millón de tokens. Configurables; el coste real depende del proveedor.
PRICE_IN, PRICE_OUT, PRICE_CACHED = 3.0, 15.0, 0.3


@dataclass
class RunSummary:
    turns: int = 0
    tokens_in: int = 0
    tokens_out: int = 0
    tokens_cached: int = 0
    tool_calls: int = 0
    gate_blocks: int = 0
    cost_usd: float = 0.0
    restart_signals: tuple[str, ...] = ()

    def to_dict(self) -> dict:
        return asdict(self)


def restart_signals(events: list[dict]) -> list[str]:
    """Reglas deterministas: cuándo conviene matar la sesión y abrir una limpia."""
    signals: list[str] = []
    questions = [e["text"] for e in events if e.get("type") == "user_question" and "text" in e]
    if len(questions) != len(set(questions)):
        signals.append("pregunta repetida")
    if sum(1 for e in events if e.get("type") == "correction") >= 2:
        signals.append("dos correcciones")
    if any(e.get("type") == "contradiction" for e in events):
        signals.append("contradice un hecho")
    reads = 0
    for e in events:
        if e.get("type") == "tool_call":
            if e.get("tool") in ("read_file", "grep"):
                reads += 1
                if reads > 10:
                    signals.append("más de 10 lecturas sin escribir")
                    break
            elif e.get("tool") in ("edit_file", "write_file"):
                reads = 0
    return signals


def summarize_run(events: list[dict]) -> RunSummary:
    s = RunSummary()
    for e in events:
        t = e.get("type")
        if t == "model_call":
            s.turns += 1
            s.tokens_in += e.get("tokens_in", 0)
            s.tokens_out += e.get("tokens_out", 0)
            s.tokens_cached += e.get("tokens_cached", 0)
        elif t == "tool_call":
            s.tool_calls += 1
        elif t == "gate" and e.get("decision") != "allow":
            s.gate_blocks += 1
    fresh_in = max(s.tokens_in - s.tokens_cached, 0)
    s.cost_usd = round((fresh_in * PRICE_IN + s.tokens_out * PRICE_OUT + s.tokens_cached * PRICE_CACHED) / 1e6, 6)
    s.restart_signals = tuple(restart_signals(events))
    return s
