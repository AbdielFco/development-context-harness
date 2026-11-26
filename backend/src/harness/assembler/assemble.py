"""Capa 2 — Ensamblador de contexto.

Orden invariante (de menor a mayor frecuencia de cambio, para prompt caching):
  1. estático/cacheable: system + tools + AGENTS.md + memory/index.md + catálogo de skills
  2. por tarea: reglas por glob + skills forzadas + spec activa
  3. estado: working/progress.md
  4. turno actual
Cada segmento registra origen, tokens y razón. Lo omitido también queda registrado.
"""

from __future__ import annotations

import tomllib
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .. import frontmatter, globs, tokens
from ..config import Config

SYSTEM_PROMPT = (
    "Eres un agente de ingeniería de software que opera dentro de un context harness. "
    "Sigue AGENTS.md. Las reglas obligatorias las imponen los hooks, no tu memoria. "
    "No lees transcripts. Si te falta contexto, nómbralo como context gap "
    "(agents_md | skill | knowledge)."
)

BLOCK_STATIC, BLOCK_TASK, BLOCK_STATE, BLOCK_TURN = 1, 2, 3, 4


class ForbiddenSourceError(ValueError):
    """Un transcript (capa 1) no puede entrar al turno vivo."""


@dataclass
class Segment:
    id: str
    origin: str
    block: int
    text: str
    cacheable: bool
    reason: str
    tokens: int = 0
    included: bool = True

    def __post_init__(self) -> None:
        if not self.tokens:
            self.tokens = tokens.count(self.text)


@dataclass
class AssembledContext:
    segments: list[Segment] = field(default_factory=list)
    budget_tokens: int = 0
    always_on_tokens: int = 0

    @property
    def included(self) -> list[Segment]:
        return [s for s in self.segments if s.included]

    @property
    def omitted(self) -> list[Segment]:
        return [s for s in self.segments if not s.included]

    @property
    def total_tokens(self) -> int:
        return sum(s.tokens for s in self.included)

    def render(self) -> str:
        return "\n\n".join(f"<!-- {s.id} -->\n{s.text}" for s in self.included)

    def to_dict(self) -> dict:
        return {
            "budget_tokens": self.budget_tokens,
            "always_on_tokens": self.always_on_tokens,
            "total_tokens": self.total_tokens,
            "segments": [{k: v for k, v in asdict(s).items() if k != "text"} for s in self.segments],
        }


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def _check_source(cfg: Config, path: Path) -> None:
    transcripts = (cfg.harness_dir / "memory" / "transcripts").resolve()
    resolved = path.resolve()
    if resolved == transcripts or transcripts in resolved.parents:
        raise ForbiddenSourceError(f"transcripts no entran al turno vivo: {path}")


def skill_catalog(cfg: Config) -> list[dict]:
    """Catálogo ligero: solo `name` + `description` (divulgación progresiva)."""
    items = []
    for skill in sorted((cfg.harness_dir / "skills").glob("*/SKILL.md")):
        meta, _ = frontmatter.split(skill.read_text(encoding="utf-8"))
        items.append(
            {
                "name": meta.get("name", skill.parent.name),
                "description": meta.get("description", ""),
                "path": skill.relative_to(cfg.root).as_posix(),
            }
        )
    return items


def load_rules(cfg: Config) -> list[dict]:
    rules = []
    for f in sorted((cfg.harness_dir / "rules").glob("*.md")):
        meta, body = frontmatter.split(f.read_text(encoding="utf-8"))
        scope = meta.get("scope", [])
        scope = [scope] if isinstance(scope, str) else scope
        rules.append({"name": f.stem, "scope": scope, "body": body, "path": f.relative_to(cfg.root)})
    return rules


def forced_skills(cfg: Config, task_type: str | None, paths: list[str]) -> list[str]:
    """Fallback determinista (hueco 5): `skills.toml` fuerza skills por tipo de tarea o glob."""
    f = cfg.harness_dir / "skills" / "skills.toml"
    if not f.is_file():
        return []
    routes = tomllib.loads(f.read_text(encoding="utf-8")).get("route", [])
    out: list[str] = []
    for r in routes:
        by_type = task_type is not None and r.get("task_type") == task_type
        by_glob = any(globs.match(r["glob"], p) for p in paths) if "glob" in r else False
        if (by_type or by_glob) and r["skill"] not in out:
            out.append(r["skill"])
    return out


def _static_segments(cfg: Config) -> list[Segment]:
    h = cfg.harness_dir
    segs = [Segment("system", "builtin", BLOCK_STATIC, SYSTEM_PROMPT, True, "instrucciones del sistema")]
    segs.append(
        Segment("agents_md", "AGENTS.md", BLOCK_STATIC, _read(cfg.root / "AGENTS.md"), True,
                "núcleo centralizado (capa 4)")
    )
    segs.append(
        Segment("memory_index", ".harness/memory/index.md", BLOCK_STATIC,
                _read(h / "memory" / "index.md"), True, "índice de memoria consolidada (capa 4)")
    )
    catalog = "\n".join(f"- {s['name']}: {s['description']} ({s['path']})" for s in skill_catalog(cfg))
    segs.append(Segment("skill_catalog", ".harness/skills/*/SKILL.md", BLOCK_STATIC,
                        "Skills disponibles:\n" + catalog, True, "catálogo (name+description)"))
    return [s for s in segs if s.text.strip()]


def audit_always_on(cfg: Config) -> dict:
    """Mide la capa siempre-inyectada contra el presupuesto. Usado por `harness audit`."""
    static = _static_segments(cfg)
    used = sum(s.tokens for s in static)
    limit = int(cfg.budget.window_tokens * cfg.budget.always_on_max_ratio)
    agents_lines = len(_read(cfg.root / "AGENTS.md").splitlines())
    index_lines = len(_read(cfg.harness_dir / "memory" / "index.md").splitlines())
    problems = []
    if used > limit:
        problems.append(f"capa siempre-inyectada {used} > {limit} tokens: mover a skills/ o rules/")
    if agents_lines > cfg.budget.agents_md_max_lines:
        problems.append(f"AGENTS.md {agents_lines} > {cfg.budget.agents_md_max_lines} líneas")
    if index_lines > cfg.budget.memory_index_max_lines:
        problems.append(f"memory/index.md {index_lines} > {cfg.budget.memory_index_max_lines} líneas")
    return {
        "always_on_tokens": used,
        "limit_tokens": limit,
        "ratio": round(used / cfg.budget.window_tokens, 4),
        "agents_md_lines": agents_lines,
        "memory_index_lines": index_lines,
        "segments": {s.id: s.tokens for s in static},
        "ok": not problems,
        "problems": problems,
    }


def assemble(
    cfg: Config,
    task: str,
    paths: list[str] | None = None,
    task_type: str | None = None,
    extra_sources: list[Path] | None = None,
) -> AssembledContext:
    paths = [p.replace("\\", "/") for p in (paths or [])]
    for src in extra_sources or []:
        _check_source(cfg, src)

    h = cfg.harness_dir
    ctx = AssembledContext(budget_tokens=int(cfg.budget.window_tokens * cfg.budget.effective_ratio))
    static = _static_segments(cfg)
    ctx.segments.extend(static)
    ctx.always_on_tokens = sum(s.tokens for s in static)

    # Bloque 2 — por tarea: reglas por glob (determinista) y skills forzadas.
    task_segs: list[Segment] = []
    for rule in load_rules(cfg):
        hit = [p for p in paths if globs.match_any(rule["scope"], p)]
        if hit:
            task_segs.append(Segment(f"rule:{rule['name']}", rule["path"].as_posix(), BLOCK_TASK,
                                     rule["body"], False, f"glob coincide con {hit[0]}"))
    catalog = {s["name"]: s for s in skill_catalog(cfg)}
    for name in forced_skills(cfg, task_type, paths):
        if name in catalog:
            body = _read(cfg.root / catalog[name]["path"])
            task_segs.append(Segment(f"skill:{name}", catalog[name]["path"], BLOCK_TASK, body, False,
                                     "forzada por skills.toml"))
    for spec in sorted((h / "specs" / "active").glob("*.md")):
        task_segs.append(Segment(f"spec:{spec.stem}", spec.relative_to(cfg.root).as_posix(),
                                 BLOCK_TASK, spec.read_text(encoding="utf-8"), False, "spec activa"))

    # Bloque 3 — estado.
    state_segs = []
    progress = _read(h / "memory" / "working" / "progress.md")
    if progress.strip():
        state_segs.append(Segment("progress", ".harness/memory/working/progress.md", BLOCK_STATE,
                                  progress, False, "estado vivo para reinicio"))

    ctx.segments.extend(task_segs + state_segs)
    ctx.segments.append(Segment("turn", "turn", BLOCK_TURN, task, False, "turno actual"))

    # Presupuesto: se omite primero lo menos crítico del bloque 2 (reglas > skills > spec).
    priority = {"rule": 0, "skill": 1, "spec": 2}
    droppable = sorted(
        (s for s in task_segs),
        key=lambda s: (priority.get(s.id.split(":")[0], 0), -s.tokens),
    )
    for seg in droppable:
        if ctx.total_tokens <= ctx.budget_tokens:
            break
        seg.included = False
        seg.reason = f"omitido por presupuesto ({seg.reason})"
    return ctx
