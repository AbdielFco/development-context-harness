"""Capa 1 — Ingesta: captura el mundo como una representación estructurada e inmutable."""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from ..config import Config

_IGNORED = {".git", ".venv", "node_modules", "__pycache__", ".pytest_cache", ".ruff_cache"}
_ENV_NAME = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=", re.M)


@dataclass(frozen=True)
class Snapshot:
    root: Path
    tree: tuple[str, ...] = ()
    git_status: tuple[str, ...] = ()
    env_names: tuple[str, ...] = ()
    active_specs: tuple[str, ...] = ()
    work_files: tuple[str, ...] = ()
    meta: dict = field(default_factory=dict)


def _tree(root: Path, limit: int) -> list[str]:
    out: list[str] = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if any(part in _IGNORED for part in rel.parts) or not p.is_file():
            continue
        out.append(rel.as_posix())
        if len(out) >= limit:
            break
    return out


def _git_status(root: Path) -> list[str]:
    try:
        res = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=root, capture_output=True, text=True, timeout=10, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    return res.stdout.splitlines() if res.returncode == 0 else []


def _env_names(root: Path) -> list[str]:
    """Solo NOMBRES desde `.env.example`. Nunca se lee `.env` (README: sin secretos al contexto)."""
    example = root / ".env.example"
    if not example.is_file():
        return []
    return sorted(set(_ENV_NAME.findall(example.read_text(encoding="utf-8"))))


def take_snapshot(cfg: Config, tree_limit: int = 500) -> Snapshot:
    root = cfg.root
    specs = sorted(
        p.relative_to(root).as_posix()
        for p in (cfg.harness_dir / "specs" / "active").glob("*.md")
    )
    work = sorted(
        p.relative_to(root).as_posix()
        for p in (cfg.docs_dir / "work").glob("*.md")
        if not p.name.startswith("0000-")
    )
    return Snapshot(
        root=root,
        tree=tuple(_tree(root, tree_limit)),
        git_status=tuple(_git_status(root)),
        env_names=tuple(_env_names(root)),
        active_specs=tuple(specs),
        work_files=tuple(work),
    )
