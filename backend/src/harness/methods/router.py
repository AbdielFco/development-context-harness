"""Enrutamiento por tamaño (SDD escalable). Reglas deterministas, no decide el LLM.

rápido  : docs/typos/comentarios/config sin lógica → editar → reviewer
normal  : light-plan (pequeño) o full-spec + aprobación humana (mediano/grande)
Ante la duda, normal.
"""

from __future__ import annotations

from dataclasses import dataclass

from .. import globs

DOC_GLOBS = ["**/*.md", "docs/**", "**/*.txt", "LICENSE", "**/*.rst"]
CONFIG_GLOBS = ["**/*.toml", "**/*.yml", "**/*.yaml", "**/*.json", "**/*.css"]


@dataclass(frozen=True)
class Route:
    lane: str            # fast | normal
    size: str            # small | medium | large
    artifact: str        # none | light-plan | full-spec
    human_approval: bool
    reason: str


def route_task(paths: list[str], changed_lines: int, has_logic: bool | None = None,
               new_interface: bool = False) -> Route:
    if not paths:
        return Route("normal", "small", "light-plan", False, "sin rutas: ante la duda, carril normal")
    non_code = all(globs.match_any(DOC_GLOBS, p) for p in paths)
    config_only = all(globs.match_any(DOC_GLOBS + CONFIG_GLOBS, p) for p in paths)
    logic = has_logic if has_logic is not None else not config_only
    if (non_code or (config_only and not logic)) and not new_interface and changed_lines <= 50:
        return Route("fast", "small", "none", False, "solo docs/config sin lógica")
    if new_interface or changed_lines > 300 or len(paths) > 8:
        return Route("normal", "large", "full-spec", True, "interfaz nueva o cambio grande")
    if changed_lines > 60 or len(paths) > 3:
        return Route("normal", "medium", "full-spec", True, "cambio mediano")
    return Route("normal", "small", "light-plan", False, "cambio pequeño con lógica")
