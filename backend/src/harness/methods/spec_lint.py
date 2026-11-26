"""Linter de specs (hueco 8): rechaza criterios de aceptación débiles (reward hacking)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .. import frontmatter

_VAGUE = re.compile(
    r"funciona(\s+correctamente)?|se\s+ve\s+bien|rápido|robusto|adecuad|apropiad|correctamente|"
    r"works\s+(correctly|well)|properly|as\s+expected|looks\s+good",
    re.I,
)
_CRITERION = re.compile(r"^\s*(?:[-*]|\d+\.)\s*(?:\*\*)?(?:GIVEN|DADO)\b", re.I)
_VERIFY = re.compile(r"verify:\s*`([^`]+)`(?:\s*(?:→|->|=>)\s*(.+))?", re.I)
_EXISTS_ONLY = re.compile(r"^\s*(?:which|command\s+-v|type|test\s+-e|ls|\[\s*-[ef])\b")
_JUDGE_ONLY = re.compile(r"verify:\s*judge\b", re.I)


@dataclass(frozen=True)
class LintIssue:
    line: int
    message: str


def lint_spec(text: str, require_full: bool = True) -> list[LintIssue]:
    """Un criterio válido: `- GIVEN … WHEN … THEN … verify: `cmd` → valor esperado`."""
    _, body = frontmatter.split(text)
    issues: list[LintIssue] = []
    n_criteria = 0
    for i, line in enumerate(text.splitlines(), 1):
        if not _CRITERION.match(line):
            continue
        n_criteria += 1
        if _JUDGE_ONLY.search(line):
            issues.append(LintIssue(i, "criterio verificable solo por judge: añade un comando determinista"))
            continue
        m = _VERIFY.search(line)
        if not m:
            issues.append(LintIssue(i, "criterio sin `verify: `comando``"))
            continue
        cmd, expected = m.group(1), (m.group(2) or "").strip()
        if not expected:
            issues.append(LintIssue(i, "criterio sin valor esperado (`→ exit 0`, `→ contiene X`…)"))
        if _EXISTS_ONLY.match(cmd):
            issues.append(LintIssue(i, "solo comprueba que algo existe, no su comportamiento"))
        if _VAGUE.search(re.sub(r"verify:.*", "", line, flags=re.I)):
            issues.append(LintIssue(i, "lenguaje vago en el criterio (¿qué se mide exactamente?)"))
    if require_full and n_criteria == 0:
        issues.append(LintIssue(0, "no hay criterios GIVEN/WHEN/THEN"))
    return issues
