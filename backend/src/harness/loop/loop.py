"""Capa 4 — Bucle de ejecución: pensar → llamar herramienta → observar. ~150 líneas, sin magia.

Cada paso pasa por: política (determinista) → herramienta → truncado → traza → transcript.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .. import hitl
from ..assembler import assemble
from ..assembler.assemble import BLOCK_STATIC
from ..config import Config
from ..memory import MemoryStore, truncate_output
from ..observe import Trace, read_trace
from ..policy import load_policy
from . import tools as T
from .providers.base import Provider


@dataclass
class RunResult:
    run_id: str
    final_text: str
    turns: int
    stopped: str                      # done | max_turns
    blocked: list[dict] = field(default_factory=list)
    events: list[dict] = field(default_factory=list)


def _decide(cfg: Config, policy, name: str, args: dict):
    if name == "bash":
        return "bash", args.get("command", ""), policy.eval_shell(args.get("command", ""))
    if name == "edit_file":
        return "edit", args.get("path", ""), policy.eval_edit(args.get("path", ""))
    return name, "", None


def run_task(
    cfg: Config,
    provider: Provider,
    task: str,
    paths: list[str] | None = None,
    task_type: str | None = None,
    run_id: str = "run",
    deterministic: bool = False,
) -> RunResult:
    policy = load_policy(cfg.harness_dir / "policy.toml")
    mem, trace = MemoryStore(cfg), Trace(cfg, run_id, deterministic)
    ctx = assemble(cfg, task, paths, task_type)
    trace.emit("assembly", **ctx.to_dict())

    system = "\n\n".join(s.text for s in ctx.included if s.block == BLOCK_STATIC)
    first = "\n\n".join(f"<!-- {s.id} -->\n{s.text}" for s in ctx.included if s.block != BLOCK_STATIC)
    messages: list[dict] = [{"role": "user", "content": first}]
    mem.append_transcript(run_id, {"kind": "user", "text": task})
    result = RunResult(run_id, "", 0, "max_turns")

    for turn in range(1, cfg.provider.max_turns + 1):
        resp = provider.complete(system, messages, T.TOOL_DEFS)
        trace.emit("model_call", turn=turn, tokens_in=resp.tokens_in, tokens_out=resp.tokens_out,
                   tokens_cached=resp.tokens_cached)
        result.turns, result.final_text = turn, resp.text
        mem.append_transcript(run_id, {"kind": "assistant", "text": resp.text,
                                       "tools": [c.name for c in resp.tool_calls]})
        messages.append({"role": "assistant", "content": resp.text,
                         "tool_calls": [{"id": c.id, "name": c.name, "args": c.args} for c in resp.tool_calls]})
        if not resp.tool_calls:
            result.stopped = "done"
            break
        for call in resp.tool_calls:
            out = _execute(cfg, policy, mem, trace, result, call)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": out})
    result.events = read_trace(cfg, run_id)
    return result


def _execute(cfg, policy, mem, trace, result, call) -> str:
    kind, subject, decision = _decide(cfg, policy, call.name, call.args)
    if decision is not None:
        approved = decision.decision == "ask" and hitl.status(cfg, kind, subject) == "approved"
        trace.emit("gate", tool=call.name, decision="allow" if approved else decision.decision,
                   rule=decision.rule, subject=subject[:200])
        if decision.decision == "deny" or (decision.decision == "ask" and not approved):
            if decision.decision == "ask":
                rid = hitl.request(cfg, kind, subject, decision.reason)
                msg = f"BLOQUEADO (pendiente de aprobación humana {rid}): {decision.reason}"
            else:
                msg = f"DENEGADO por política: {decision.reason}"
            result.blocked.append({"tool": call.name, "subject": subject, "reason": decision.reason})
            return msg
    try:
        if call.name == "read_file":
            res = T.read_file(cfg.root, call.args["path"])
        elif call.name == "grep":
            res = T.grep(cfg.root, call.args["pattern"], call.args.get("path", "."))
        elif call.name == "edit_file":
            res = T.edit_file(cfg.root, call.args["path"], call.args["content"])
        elif call.name == "bash":
            res = T.bash(cfg.root, call.args["command"], cfg.provider.command_timeout_s)
        else:
            res = T.ToolResult(f"herramienta desconocida: {call.name}", 1)
    except (T.ToolError, KeyError) as exc:
        res = T.ToolResult(f"error de herramienta: {exc}", 1)
    t = truncate_output(res.output, res.exit_code, cfg.truncation, mem.artifacts, call.id)
    trace.emit("tool_call", tool=call.name, exit_code=res.exit_code, truncated=t.truncated,
               out_tokens=len(t.text) // 4)
    mem.append_transcript(trace.run_id, {"kind": "tool", "tool": call.name, "exit_code": res.exit_code,
                                         "text": t.text})
    return t.text
