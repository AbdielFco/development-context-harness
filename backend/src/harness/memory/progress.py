"""Contrato de `working/progress.md` (hueco 9): frontmatter + secciones obligatorias."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .. import frontmatter

PROGRESS_SECTIONS = (
    "Objective", "Approved plan", "Done", "Remaining",
    "Decisions", "Findings", "Gate reports", "Next session",
)
REQUIRED_META = ("task", "phase", "size", "session", "updated")
PHASES = ("plan", "implement", "verify", "done")
SIZES = ("small", "medium", "large")
_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2})?(Z|[+-]\d{2}:\d{2})?)?$")


class ProgressError(ValueError):
    pass


@dataclass(frozen=True)
class Progress:
    meta: dict
    sections: dict[str, str]

    @property
    def remaining(self) -> str:
        return self.sections["Remaining"]

    @property
    def next_session(self) -> str:
        return self.sections["Next session"]


def parse_progress(text: str) -> Progress:
    meta, body = frontmatter.split(text)
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in body.splitlines():
        m = re.match(r"^##\s+(.+?)\s*(?:#.*)?$", line)
        if m:
            current = m.group(1).strip()
            sections[current] = []
        elif current is not None:
            sections[current].append(line)
    return Progress(meta, {k: "\n".join(v).strip() for k, v in sections.items()})


def validate_progress(text: str) -> list[str]:
    """Devuelve la lista de problemas (vacía = válido)."""
    p = parse_progress(text)
    errors = [f"falta frontmatter: {k}" for k in REQUIRED_META if k not in p.meta]
    if p.meta.get("phase") not in (*PHASES, None):
        errors.append(f"phase inválida: {p.meta['phase']} (esperado {PHASES})")
    if p.meta.get("size") not in (*SIZES, None):
        errors.append(f"size inválido: {p.meta['size']} (esperado {SIZES})")
    if "session" in p.meta and not str(p.meta["session"]).isdigit():
        errors.append("session debe ser un entero")
    if "updated" in p.meta and not _ISO.match(str(p.meta["updated"])):
        errors.append("updated debe ser ISO-8601")
    errors += [f"falta sección: {s}" for s in PROGRESS_SECTIONS if s not in p.sections]
    if p.meta.get("phase") not in ("done", None) and p.sections.get("Remaining", "x") == "":
        errors.append("Remaining vacío con fase no terminada")
    return errors


def render_progress(meta: dict, sections: dict[str, str]) -> str:
    head = "\n".join(f"{k}: {v}" for k, v in meta.items())
    body = "\n\n".join(f"## {name}\n{sections.get(name, '')}".rstrip() for name in PROGRESS_SECTIONS)
    return f"---\n{head}\n---\n{body}\n"


def advance_progress(text: str, step: str, now: str, next_action: str = "") -> str:
    """Cierra un ítem: lo mueve de Remaining a Done, sube `session` y fija la próxima acción."""
    p = parse_progress(text)
    meta, sec = dict(p.meta), dict(p.sections)
    remaining = [ln for ln in sec.get("Remaining", "").splitlines() if ln.strip()]
    remaining = [ln for ln in remaining if step not in ln]
    sec["Remaining"] = "\n".join(remaining)
    sec["Done"] = (sec.get("Done", "") + f"\n- ✓ {step}").strip()
    sec["Next session"] = next_action or (remaining[0].lstrip("- ").strip() if remaining else "cerrar tarea")
    meta["session"] = str(int(meta.get("session", 0)) + 1)
    meta["updated"] = now
    if not remaining:
        meta["phase"] = "done"
    return render_progress(meta, sec)
