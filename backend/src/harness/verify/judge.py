"""LLM-as-a-judge con rúbrica versionada. Solo entra al gate si supera el acuerdo mínimo con humanos."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

JudgeFn = Callable[[str, str], str]   # (rúbrica, salida) -> "PASS" | "FAIL"


@dataclass
class Judge:
    rubric: str
    fn: JudgeFn
    agreement: float | None = None   # None = sin calibrar → no puede bloquear

    def evaluate(self, output: str) -> str:
        verdict = self.fn(self.rubric, output).strip().upper()
        if verdict not in ("PASS", "FAIL"):
            raise ValueError(f"veredicto inválido del judge: {verdict!r}")
        return verdict

    def can_gate(self, min_agreement: float) -> bool:
        return self.agreement is not None and self.agreement >= min_agreement


def calibrate(rubric_path: Path, calibration_path: Path, fn: JudgeFn) -> Judge:
    """Mide el acuerdo del judge contra ejemplos etiquetados por humanos (JSONL: output, human)."""
    rubric = rubric_path.read_text(encoding="utf-8")
    rows = [json.loads(ln) for ln in calibration_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    judge = Judge(rubric, fn)
    if not rows:
        return judge
    agree = sum(1 for r in rows if judge.evaluate(r["output"]) == r["human"].upper())
    judge.agreement = agree / len(rows)
    return judge
