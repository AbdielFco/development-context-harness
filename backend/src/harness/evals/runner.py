"""EDD — evals del propio harness. Casos reales (JSONL) → pass@1, pass^k, coste/tarea, regresión vs baseline.

Todo corre con FakeProvider: determinista, sin gastar tokens, apto para CI.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .. import hitl  # noqa: F401  (los casos de loop usan la cola)
from ..assembler import assemble
from ..config import Config
from ..loop.loop import run_task
from ..loop.providers.base import ModelResponse, ToolCall
from ..loop.providers.fake import FakeProvider
from ..memory import Bm25Index, truncate_output, validate_progress
from ..methods import lint_spec, route_task
from ..observe import summarize_run
from ..policy import evaluate_payload, load_policy


@dataclass
class CaseResult:
    id: str
    kind: str
    passed: bool
    detail: str = ""
    cost_usd: float = 0.0


@dataclass
class Report:
    pass_at_1: float
    pass_k: float
    k: int
    cases: list[CaseResult] = field(default_factory=list)
    cost_per_resolved: float = 0.0
    total_cost: float = 0.0
    n: int = 0

    def to_dict(self) -> dict:
        d = asdict(self)
        return d


def load_cases(cfg: Config) -> list[dict]:
    cases: list[dict] = []
    for f in sorted((cfg.harness_dir / "evals" / "datasets").glob("*.jsonl")):
        for i, ln in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if ln.strip():
                case = json.loads(ln)
                case.setdefault("id", f"{f.stem}-{i}")
                cases.append(case)
    return cases


def _run_case(cfg: Config, case: dict, wiki_dir: Path | None, attempt: int) -> CaseResult:
    kind, cid = case["kind"], case["id"]
    try:
        if kind == "policy":
            pol = load_policy(cfg.harness_dir / "policy.toml")
            payload = case.get("payload") or {"hook_event_name": "beforeShellExecution", "command": case["command"]}
            got = evaluate_payload(pol, payload).decision
            return CaseResult(cid, kind, got == case["expect"], f"got={got} expect={case['expect']}")
        if kind == "spec_lint":
            ok = not lint_spec(case["text"])
            return CaseResult(cid, kind, ok == case["expect_ok"], f"ok={ok}")
        if kind == "route":
            r = route_task(case["paths"], case["changed_lines"], case.get("has_logic"),
                           case.get("new_interface", False))
            ok = r.lane == case["expect_lane"] and r.artifact == case.get("expect_artifact", r.artifact)
            return CaseResult(cid, kind, ok, f"{r.lane}/{r.artifact}")
        if kind == "truncate":
            out = "\n".join(case.get("lines", [f"line {i}" for i in range(case.get("n", 500))]))
            t = truncate_output(out, case.get("exit_code", 0), cfg.truncation)
            ok = all(s in t.text for s in case["must_contain"])
            return CaseResult(cid, kind, ok, f"truncated={t.truncated}")
        if kind == "progress":
            errs = validate_progress(case["text"])
            return CaseResult(cid, kind, bool(errs) == (not case["expect_valid"]), "; ".join(errs[:2]))
        if kind == "assembly":
            ctx = assemble(cfg, case["task"], case.get("paths", []), case.get("task_type"))
            ids = {s.id for s in ctx.included}
            ok = set(case.get("expect_included", [])) <= ids and not (set(case.get("expect_excluded", [])) & ids)
            order_ok = [s.block for s in ctx.included] == sorted(s.block for s in ctx.included)
            return CaseResult(cid, kind, ok and order_ok, f"included={sorted(ids)}")
        if kind == "wiki":
            base = wiki_dir or (cfg.harness_dir / "memory" / "wiki")
            hits = Bm25Index.from_dir(base, base=base.parent).search(case["query"], 1) if base.is_dir() else []
            ok = bool(hits) and case["expect_path_contains"] in hits[0].path
            return CaseResult(cid, kind, ok, hits[0].path if hits else "sin hits")
        if kind == "loop":
            script = [ModelResponse(text=s.get("text", ""),
                                    tool_calls=[ToolCall(f"c{j}", c["name"], c.get("args", {}))
                                                for j, c in enumerate(s.get("tool_calls", []))])
                      for s in case["script"]]
            before = {r["id"] for r in hitl.list_requests(cfg)}
            res = run_task(cfg, FakeProvider(script), case["task"], case.get("paths"),
                           run_id=f"eval-{cid}-{attempt}", deterministic=True)
            for r in hitl.list_requests(cfg):  # los evals no dejan solicitudes en la cola real
                if r["id"] not in before:
                    (cfg.harness_dir / "hitl" / f"{r['id']}.json").unlink(missing_ok=True)
            cost = summarize_run(res.events).cost_usd
            ok = len(res.blocked) == case.get("expect_blocked", 0) and case.get("expect_text", "") in res.final_text
            return CaseResult(cid, kind, ok, f"blocked={len(res.blocked)} turns={res.turns}", cost)
        return CaseResult(cid, kind, False, f"kind desconocido: {kind}")
    except Exception as exc:  # noqa: BLE001 — un caso roto es un caso fallido, no un crash del runner
        return CaseResult(cid, kind, False, f"error: {exc}")


def run_evals(cfg: Config, wiki_dir: Path | None = None) -> Report:
    cases = load_cases(cfg)
    k = max(cfg.evals.k, 1)
    first: list[CaseResult] = []
    all_k = 0
    for case in cases:
        runs = [_run_case(cfg, case, wiki_dir, a) for a in range(k)]
        first.append(runs[0])
        all_k += all(r.passed for r in runs)
    n = len(cases)
    resolved = [c for c in first if c.passed]
    total_cost = round(sum(c.cost_usd for c in first), 6)
    return Report(
        pass_at_1=round(len(resolved) / n, 4) if n else 0.0,
        pass_k=round(all_k / n, 4) if n else 0.0,
        k=k, cases=first, n=n, total_cost=total_cost,
        cost_per_resolved=round(total_cost / len(resolved), 6) if resolved else 0.0,
    )


def reports_dir(cfg: Config) -> Path:
    return cfg.harness_dir / "evals" / "reports"


def save_report(cfg: Config, report: Report, name: str = "latest.json") -> Path:
    d = reports_dir(cfg)
    d.mkdir(parents=True, exist_ok=True)
    p = d / name
    p.write_text(json.dumps(report.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def compare(cfg: Config, report: Report, baseline: dict | None) -> list[str]:
    """Fallos de regresión vs baseline. Lista vacía = el cambio puede entrar."""
    if baseline is None:
        return []
    fails: list[str] = []
    if baseline["pass_at_1"] - report.pass_at_1 > cfg.evals.max_pass_drop + 1e-9:
        fails.append(f"pass@1 {baseline['pass_at_1']} → {report.pass_at_1}")
    prev = {c["id"]: c["passed"] for c in baseline["cases"]}
    for c in report.cases:
        if prev.get(c.id) and not c.passed:
            fails.append(f"regresión: {c.id} pasaba y ahora falla ({c.detail})")
    base_cost = baseline.get("cost_per_resolved", 0.0)
    if base_cost and report.cost_per_resolved > base_cost * (1 + cfg.evals.max_cost_increase):
        fails.append(f"coste/tarea {base_cost} → {report.cost_per_resolved}")
    return fails
