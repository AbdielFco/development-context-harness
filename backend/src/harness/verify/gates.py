"""Capa 5 — Verificación determinista. El compilador no alucina: éxito o error exacto."""

from __future__ import annotations

import subprocess
from dataclasses import asdict, dataclass

from ..config import Config
from ..memory import truncate_output


@dataclass
class GateResult:
    name: str
    passed: bool
    kind: str                # det | judge | human
    evidence: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def run_gate(cfg: Config, name: str, command: str, timeout_s: int = 600) -> GateResult:
    try:
        r = subprocess.run(command, shell=True, cwd=cfg.root, capture_output=True, text=True,
                           timeout=timeout_s, check=False)
    except subprocess.TimeoutExpired:
        return GateResult(name, False, "det", f"timeout tras {timeout_s}s")
    out = truncate_output(r.stdout + r.stderr, r.returncode, cfg.truncation)
    return GateResult(name, r.returncode == 0, "det", out.text)


def stop_gate(cfg: Config) -> list[GateResult]:
    """Gate de cierre (`on_stop`): impide terminar si lint o tests fallan."""
    return [run_gate(cfg, "lint", cfg.verify.lint_cmd), run_gate(cfg, "tests", cfg.verify.test_cmd)]
