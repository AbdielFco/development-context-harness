"""Política de truncado (hueco 10). Nunca se pierde el exit code ni un traceback."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from ..config import Truncation

_SIGNAL = re.compile(r"error|traceback|exception|fail|panic", re.I)


@dataclass(frozen=True)
class Truncated:
    text: str
    truncated: bool
    artifact: Path | None
    full_lines: int


def truncate_output(
    output: str,
    exit_code: int | None,
    cfg: Truncation,
    artifacts_dir: Path | None = None,
    artifact_id: str = "out",
) -> Truncated:
    lines = output.splitlines()
    size = len(output.encode("utf-8"))
    footer = f"[exit_code={exit_code}]" if exit_code is not None else ""
    if len(lines) <= cfg.max_lines and size <= cfg.max_bytes:
        text = output if not footer else f"{output}\n{footer}"
        return Truncated(text, False, None, len(lines))

    artifact: Path | None = None
    if artifacts_dir is not None:
        artifacts_dir.mkdir(parents=True, exist_ok=True)
        artifact = artifacts_dir / f"output_{artifact_id}.txt"
        artifact.write_text(output, encoding="utf-8")

    head = lines[: cfg.head_lines]
    tail = lines[-cfg.tail_lines :] if cfg.tail_lines else []
    kept = set(range(len(head))) | set(range(len(lines) - len(tail), len(lines)))
    # Líneas de señal fuera de cabeza/cola: siempre se conservan (con tope para no reventar).
    signal = [(i, ln) for i, ln in enumerate(lines) if i not in kept and _SIGNAL.search(ln)][:40]
    parts = head
    if signal:
        parts = [*parts, f"… [{len(lines)} líneas; líneas de señal] …", *(ln for _, ln in signal)]
    parts = [*parts, f"… [truncado: {len(lines)} líneas en total] …", *tail]
    ref = f"[salida completa: {artifact}]" if artifact else "[salida completa no guardada]"
    text = "\n".join([*parts, ref, footer]).rstrip()
    return Truncated(text, True, artifact, len(lines))
