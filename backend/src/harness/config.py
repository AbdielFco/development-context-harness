"""Carga y valida `harness.toml`. Falla temprano con mensajes claros."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class Budget:
    window_tokens: int = 200_000
    effective_ratio: float = 0.5
    always_on_max_ratio: float = 0.15
    compaction_trigger: float = 0.65
    agents_md_max_lines: int = 150
    memory_index_max_lines: int = 200
    max_json_tools: int = 15


@dataclass(frozen=True)
class Truncation:
    max_lines: int = 80
    max_bytes: int = 8192
    head_lines: int = 40
    tail_lines: int = 20


@dataclass(frozen=True)
class MemoryCfg:
    transcript_retention_days: int = 30
    max_wiki_notes: int = 40
    promote_min_sessions: int = 3


@dataclass(frozen=True)
class ProviderCfg:
    name: str = "fake"
    model: str = "claude-sonnet-5-5"
    max_turns: int = 20
    command_timeout_s: int = 60


@dataclass(frozen=True)
class EvalsCfg:
    k: int = 3
    max_pass_drop: float = 0.0
    max_cost_increase: float = 0.2


@dataclass(frozen=True)
class JudgeCfg:
    min_agreement: float = 0.8


@dataclass(frozen=True)
class VerifyCfg:
    test_cmd: str = "pytest -q"
    lint_cmd: str = "ruff check ."


@dataclass(frozen=True)
class Paths:
    harness_dir: str = ".harness"
    docs_dir: str = "docs"


@dataclass(frozen=True)
class Config:
    root: Path
    paths: Paths = field(default_factory=Paths)
    budget: Budget = field(default_factory=Budget)
    truncation: Truncation = field(default_factory=Truncation)
    memory: MemoryCfg = field(default_factory=MemoryCfg)
    provider: ProviderCfg = field(default_factory=ProviderCfg)
    evals: EvalsCfg = field(default_factory=EvalsCfg)
    judge: JudgeCfg = field(default_factory=JudgeCfg)
    verify: VerifyCfg = field(default_factory=VerifyCfg)

    @property
    def harness_dir(self) -> Path:
        return self.root / self.paths.harness_dir

    @property
    def docs_dir(self) -> Path:
        return self.root / self.paths.docs_dir


def find_root(start: Path | None = None) -> Path:
    env = os.environ.get("HARNESS_ROOT")
    if env:
        return Path(env).resolve()
    here = (start or Path.cwd()).resolve()
    for candidate in (here, *here.parents):
        if (candidate / "harness.toml").is_file():
            return candidate
    raise ConfigError("harness.toml no encontrado (usa HARNESS_ROOT o corre desde el repo)")


def _section(cls, raw: dict, name: str):
    data = raw.get(name, {})
    if not isinstance(data, dict):
        raise ConfigError(f"[{name}] debe ser una tabla")
    known = {f.name: f for f in fields(cls)}
    unknown = set(data) - set(known)
    if unknown:
        raise ConfigError(f"[{name}] claves desconocidas: {sorted(unknown)}")
    for key, value in data.items():
        default = known[key].default
        if isinstance(default, bool) or not isinstance(default, (int, float, str)):
            continue
        ok = isinstance(value, (int, float)) if isinstance(default, (int, float)) else isinstance(
            value, str
        )
        if not ok or isinstance(value, bool):
            raise ConfigError(f"[{name}].{key} debe ser {type(default).__name__}")
    return cls(**data)


def load_config(root: Path | None = None) -> Config:
    root = (root or find_root()).resolve()
    path = root / "harness.toml"
    if not path.is_file():
        raise ConfigError(f"falta {path}")
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    cfg = Config(
        root=root,
        paths=_section(Paths, raw, "paths"),
        budget=_section(Budget, raw, "budget"),
        truncation=_section(Truncation, raw, "truncation"),
        memory=_section(MemoryCfg, raw, "memory"),
        provider=_section(ProviderCfg, raw, "provider"),
        evals=_section(EvalsCfg, raw, "evals"),
        judge=_section(JudgeCfg, raw, "judge"),
        verify=_section(VerifyCfg, raw, "verify"),
    )
    b = cfg.budget
    for name in ("effective_ratio", "always_on_max_ratio", "compaction_trigger"):
        if not 0 < getattr(b, name) <= 1:
            raise ConfigError(f"[budget].{name} debe estar en (0, 1]")
    t = cfg.truncation
    if t.head_lines + t.tail_lines >= t.max_lines:
        raise ConfigError("[truncation] head_lines + tail_lines debe ser < max_lines")
    return cfg
