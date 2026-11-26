"""Reinicio por subtarea: cada ítem del plan corre en una ventana limpia; el estado vive en disco."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from ..config import Config
from ..memory import MemoryStore, advance_progress, parse_progress
from .loop import RunResult, run_task
from .providers.base import Provider


def run_subtasks(
    cfg: Config,
    provider_factory: Callable[[int], Provider],
    steps: list[str],
    paths: list[str] | None = None,
    run_prefix: str = "sub",
    deterministic: bool = False,
) -> list[RunResult]:
    """Cada paso arranca con AGENTS.md + progress.md (nunca con el chat del paso anterior)."""
    mem = MemoryStore(cfg)
    results: list[RunResult] = []
    for i, step in enumerate(steps, 1):
        progress = mem.read_progress()
        resume = ""
        if progress:
            resume = f"\nRetoma desde Remaining. Próxima acción: {parse_progress(progress).next_session}"
        res = run_task(cfg, provider_factory(i), f"Subtarea {i}/{len(steps)}: {step}{resume}", paths,
                       run_id=f"{run_prefix}-{i}", deterministic=deterministic)
        results.append(res)
        if progress:
            mem.write_progress(advance_progress(progress, step, datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")))
        if res.blocked:  # un bloqueo HITL detiene la cadena: el humano decide
            break
    return results
