"""Sub-agentes con contexto aislado: su historial ruidoso se descarta; solo vuelve un reporte estructurado."""

from __future__ import annotations

from dataclasses import dataclass, field

from .. import tokens

CONTEXT_GAPS = ("agents_md", "skill", "knowledge", "none")


@dataclass
class Report:
    status: str                                  # PASS | FAIL
    summary: str
    findings: list[str] = field(default_factory=list)
    context_gap: str = "none"

    def __post_init__(self) -> None:
        if self.status not in ("PASS", "FAIL"):
            raise ValueError("status debe ser PASS o FAIL")
        if self.context_gap not in CONTEXT_GAPS:
            raise ValueError(f"context_gap debe ser uno de {CONTEXT_GAPS}")

    def render(self) -> str:
        body = "\n".join(f"- {f}" for f in self.findings)
        return f"[{self.status}] {self.summary}\n{body}\ncontext_gap: {self.context_gap}".strip()


def enforce_budget(report: Report, max_tokens: int) -> Report:
    """El hilo principal nunca recibe más de `max_tokens` de un sub-agente."""
    kept: list[str] = []
    used = tokens.count(report.summary)
    for f in report.findings:
        cost = tokens.count(f)
        if used + cost > max_tokens:
            kept.append(f"… {len(report.findings) - len(kept)} hallazgos omitidos por presupuesto")
            break
        kept.append(f)
        used += cost
    return Report(report.status, report.summary, kept, report.context_gap)
