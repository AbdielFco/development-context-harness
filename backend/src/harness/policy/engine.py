"""Gates deterministas (allow / ask / deny). SOLO stdlib: los hooks lo cargan sin el venv.

Única implementación de la política: la usan `.harness/hooks/*.py` y el bucle propio.
Regla de resolución: gana lo más restrictivo (deny > ask > allow). Fail-closed ante cualquier error.
"""

from __future__ import annotations

import json
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

try:  # `harness.globs` es stdlib puro; el import relativo falla si se carga suelto.
    from ..globs import match_any
except ImportError:  # pragma: no cover
    from harness.globs import match_any

_ORDER = {"allow": 0, "ask": 1, "deny": 2}
EDIT_TOOLS = {"Write", "Edit", "StrReplace", "Delete", "EditNotebook", "MultiEdit", "NotebookEdit"}
SHELL_TOOLS = {"Bash", "Shell", "shell"}


class PolicyError(RuntimeError):
    pass


@dataclass(frozen=True)
class Decision:
    decision: str  # allow | ask | deny
    reason: str = ""
    rule: str = ""

    @property
    def blocked(self) -> bool:
        return self.decision != "allow"


@dataclass(frozen=True)
class ShellRule:
    name: str
    pattern: re.Pattern[str]
    decision: str
    reason: str


@dataclass(frozen=True)
class Policy:
    shell: tuple[ShellRule, ...] = ()
    protected: tuple[str, ...] = ()
    protected_decision: str = "ask"
    irreversible: tuple[str, ...] = ()
    meta: dict = field(default_factory=dict)

    def eval_shell(self, command: str) -> Decision:
        if not isinstance(command, str):
            return Decision("deny", "comando no es string", "malformed")
        worst = Decision("allow")
        for rule in self.shell:
            if rule.pattern.search(command) and _ORDER[rule.decision] > _ORDER[worst.decision]:
                worst = Decision(rule.decision, rule.reason, rule.name)
        return worst

    def eval_edit(self, path: str) -> Decision:
        if not isinstance(path, str):
            return Decision("deny", "path no es string", "malformed")
        if match_any(list(self.protected), path.replace("\\", "/")):
            return Decision(self.protected_decision, "edita la política/hooks (autoprotección)", "protected")
        return Decision("allow")


def load_policy(path: Path) -> Policy:
    if not path.is_file():
        raise PolicyError(f"falta {path}")
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    rules = []
    for r in raw.get("shell", []):
        if r.get("decision") not in _ORDER:
            raise PolicyError(f"decision inválida en regla {r.get('name')}")
        rules.append(ShellRule(r["name"], re.compile(r["pattern"], re.I | re.S), r["decision"], r.get("reason", "")))
    prot = raw.get("protected", {})
    return Policy(
        shell=tuple(rules),
        protected=tuple(prot.get("globs", [])),
        protected_decision=prot.get("decision", "ask"),
        irreversible=tuple(raw.get("irreversible", {}).get("actions", [])),
        meta=raw.get("meta", {}),
    )


def evaluate_payload(policy: Policy, payload: object) -> Decision:
    """Entiende payloads de Claude Code (PreToolUse) y de Cursor (beforeShellExecution/preToolUse).

    Cualquier forma inesperada se NIEGA (ADR 0004: fail-closed).
    """
    if not isinstance(payload, dict):
        return Decision("deny", "payload ilegible", "malformed")
    event = payload.get("hook_event_name", "")
    if event == "beforeShellExecution" or ("command" in payload and "tool_name" not in payload):
        return policy.eval_shell(payload.get("command"))  # type: ignore[arg-type]
    tool = payload.get("tool_name")
    inp = payload.get("tool_input", {})
    if not isinstance(tool, str) or not isinstance(inp, dict):
        return Decision("deny", "payload sin tool_name/tool_input válidos", "malformed")
    if tool in SHELL_TOOLS:
        return policy.eval_shell(inp.get("command"))  # type: ignore[arg-type]
    if tool in EDIT_TOOLS:
        target = inp.get("file_path") or inp.get("path") or inp.get("notebook_path")
        return policy.eval_edit(target)  # type: ignore[arg-type]
    return Decision("allow")


def format_response(decision: Decision, event: str) -> dict:
    """Respuesta en la forma que espera cada caller (las dos a la vez si no se conoce)."""
    cursor = {"permission": decision.decision, "user_message": decision.reason, "agent_message": decision.reason}
    claude = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision.decision,
            "permissionDecisionReason": decision.reason,
        }
    }
    if event == "beforeShellExecution":
        return cursor
    if event in ("PreToolUse", "preToolUse"):
        return claude if event == "PreToolUse" else {**cursor, **claude}
    return {**cursor, **claude}


def main_hook(policy_path: Path, stdin_text: str) -> tuple[int, str]:
    """Núcleo de los hooks: devuelve (exit_code, stdout). deny → exit 2."""
    try:
        policy = load_policy(policy_path)
        try:
            payload = json.loads(stdin_text)
        except json.JSONDecodeError:
            payload = None
        event = payload.get("hook_event_name", "") if isinstance(payload, dict) else ""
        decision = evaluate_payload(policy, payload)
    except Exception as exc:  # noqa: BLE001 — fail-closed por diseño
        decision, event = Decision("deny", f"error en el gate: {exc}", "error"), ""
    out = json.dumps(format_response(decision, event), ensure_ascii=False)
    return (2 if decision.decision == "deny" else 0), out
