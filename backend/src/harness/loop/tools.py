"""Herramientas del bucle. Pocas (<15), tipadas, con policy y truncado aplicados por el bucle."""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path


class ToolError(RuntimeError):
    pass


@dataclass(frozen=True)
class ToolResult:
    output: str
    exit_code: int = 0


def _safe(root: Path, rel: str) -> Path:
    p = (root / rel).resolve()
    if root.resolve() not in (p, *p.parents):
        raise ToolError(f"ruta fuera del repo: {rel}")
    return p


def read_file(root: Path, path: str) -> ToolResult:
    p = _safe(root, path)
    if not p.is_file():
        return ToolResult(f"no existe: {path}", 1)
    return ToolResult(p.read_text(encoding="utf-8", errors="replace"))


def grep(root: Path, pattern: str, path: str = ".") -> ToolResult:
    """Búsqueda agéntica bajo demanda (README §4): sigue pistas reales, no similitud de chunks."""
    base = _safe(root, path)
    rx = re.compile(pattern)
    lines: list[str] = []
    for f in sorted(base.rglob("*") if base.is_dir() else [base]):
        if not f.is_file() or any(x in f.parts for x in (".git", ".venv", "__pycache__", "traces", "transcripts")):
            continue
        try:
            for i, ln in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                if rx.search(ln):
                    lines.append(f"{f.relative_to(root).as_posix()}:{i}:{ln}")
        except (UnicodeDecodeError, OSError):
            continue
    return ToolResult("\n".join(lines) or "(sin coincidencias)", 0 if lines else 1)


def edit_file(root: Path, path: str, content: str) -> ToolResult:
    p = _safe(root, path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return ToolResult(f"escrito {path} ({len(content)} bytes)")


def bash(root: Path, command: str, timeout_s: int = 60) -> ToolResult:
    """Ejecución con timeout. El aislamiento real (contenedor/microVM) lo da sandbox.Dockerfile."""
    try:
        r = subprocess.run(
            command, shell=True, cwd=root, capture_output=True, text=True, timeout=timeout_s, check=False
        )
    except subprocess.TimeoutExpired:
        return ToolResult(f"timeout tras {timeout_s}s", 124)
    return ToolResult((r.stdout + r.stderr), r.returncode)


TOOL_DEFS = [
    {"name": "read_file", "description": "Lee un archivo del repo.",
     "schema": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}},
    {"name": "grep", "description": "Busca una regex en el repo (path:line).",
     "schema": {"type": "object", "properties": {"pattern": {"type": "string"}, "path": {"type": "string"}},
                "required": ["pattern"]}},
    {"name": "edit_file", "description": "Escribe un archivo completo.",
     "schema": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
                "required": ["path", "content"]}},
    {"name": "bash", "description": "Ejecuta un comando de shell (sujeto a la política).",
     "schema": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}},
]
