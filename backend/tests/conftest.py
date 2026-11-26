import shutil
from pathlib import Path

import pytest

from harness.config import load_config

REAL = Path(__file__).resolve().parents[2]


@pytest.fixture()
def repo(tmp_path):
    """Repo mínimo y aislado con la configuración real del harness."""
    for name in ("AGENTS.md", "harness.toml"):
        shutil.copy(REAL / name, tmp_path / name)
    h = tmp_path / ".harness"
    shutil.copytree(REAL / ".harness" / "rules", h / "rules")
    shutil.copytree(REAL / ".harness" / "skills", h / "skills")
    shutil.copy(REAL / ".harness" / "policy.toml", h / "policy.toml")
    (h / "memory").mkdir(parents=True)
    shutil.copy(REAL / ".harness" / "memory" / "index.md", h / "memory" / "index.md")
    shutil.copytree(REAL / ".harness" / "memory" / "wiki", h / "memory" / "wiki")
    shutil.copytree(REAL / ".harness" / "evals" / "datasets", h / "evals" / "datasets")
    (h / "specs" / "active").mkdir(parents=True)
    (tmp_path / "docs" / "knowledge").mkdir(parents=True)
    (tmp_path / "docs" / "work").mkdir(parents=True)
    return load_config(tmp_path)


VALID_PROGRESS = """---
task: T-1
phase: implement
size: small
session: 1
updated: 2026-11-26T10:00:00Z
---
## Objective
hacer x

## Approved plan
- paso a
- paso b

## Done
nada

## Remaining
- paso a
- paso b

## Decisions
-

## Findings
-

## Gate reports
-

## Next session
paso a
"""
