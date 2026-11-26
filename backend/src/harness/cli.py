"""CLI `harness`: init | audit | assemble | index | run | evals | dream | prune | serve."""

from __future__ import annotations

import argparse
import json
import sys

from .assembler import assemble, audit_always_on
from .config import ConfigError, load_config
from .memory import MemoryStore, search_knowledge, validate_progress


def _p(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def cmd_audit(cfg, _a) -> int:
    res = audit_always_on(cfg)
    _p(res)
    return 0 if res["ok"] else 1


def cmd_assemble(cfg, a) -> int:
    ctx = assemble(cfg, a.task, a.paths, a.task_type)
    if a.render:
        print(ctx.render())
    else:
        _p(ctx.to_dict())
    return 0


def cmd_index(cfg, a) -> int:
    hits = search_knowledge(cfg.docs_dir / "knowledge", a.query, a.limit)
    for h in hits:
        print(f"{h.path}:{h.line}\t{h.score}\t{h.snippet}")
    return 0 if hits else 1


def cmd_check_progress(cfg, _a) -> int:
    text = MemoryStore(cfg).read_progress()
    if text is None:
        print("[OK] sin progress.md (no hay tarea en curso)")
        return 0
    errs = validate_progress(text)
    for e in errs:
        print(f"[FAIL] progress.md: {e}")
    return 1 if errs else 0


def cmd_evals(cfg, a) -> int:
    from .evals import compare, run_evals, save_report

    wiki = (MemoryStore(cfg).proposals / a.against / "wiki") if a.against else None
    report = run_evals(cfg, wiki)
    path = save_report(cfg, report)
    if a.update_baseline:
        save_report(cfg, report, "baseline.json")
    base_f = path.parent / "baseline.json"
    baseline = json.loads(base_f.read_text(encoding="utf-8")) if base_f.is_file() and not a.update_baseline else None
    fails = compare(cfg, report, baseline)
    print(f"pass@1={report.pass_at_1} pass^{report.k}={report.pass_k} casos={report.n} "
          f"coste/tarea=${report.cost_per_resolved}")
    for c in report.cases:
        if not c.passed:
            print(f"  FAIL {c.id} [{c.kind}] {c.detail}")
    for f in fails:
        print(f"  REGRESIÓN {f}")
    return 1 if fails or report.pass_at_1 < 1.0 and baseline is None and not a.update_baseline else 0


def cmd_dream(cfg, a) -> int:
    from .dreaming import apply_proposal, approve_proposal, consolidate
    from .evals import compare, run_evals

    if a.approve:
        approve_proposal(cfg, a.approve)
        print(f"aprobada por humano: {a.approve}")
        return 0
    if a.apply:
        mem = MemoryStore(cfg)
        report = run_evals(cfg, mem.proposals / a.apply / "wiki")
        base_f = cfg.harness_dir / "evals" / "reports" / "baseline.json"
        baseline = json.loads(base_f.read_text(encoding="utf-8")) if base_f.is_file() else None
        fails = compare(cfg, report, baseline)
        try:
            apply_proposal(cfg, a.apply, evals_ok=not fails)
        except PermissionError as exc:
            print(f"[FAIL] {exc}")
            return 1
        print("wiki reemplazada (respaldo en la propuesta)")
        return 0
    prop = consolidate(cfg)
    print(f"propuesta {prop.id}: +{len(prop.promoted)} -{len(prop.deleted)} fusión {len(prop.merged)} "
          f"→ {prop.path}")
    return 0


def cmd_prune(cfg, _a) -> int:
    removed = MemoryStore(cfg).prune()
    print(f"transcripts borrados: {len(removed)}")
    return 0


def cmd_run(cfg, a) -> int:
    from .loop import get_provider, run_task

    res = run_task(cfg, get_provider(cfg), a.task, a.paths, a.task_type, run_id=a.run_id)
    print(res.final_text)
    return 0 if res.stopped == "done" else 1


def cmd_serve(cfg, a) -> int:
    import uvicorn

    from .api import create_app

    uvicorn.run(create_app(cfg), host=a.host, port=a.port)
    return 0


def cmd_stop_gate(cfg, _a) -> int:
    from .verify import stop_gate

    results = stop_gate(cfg)
    for r in results:
        print(f"[{'OK' if r.passed else 'FAIL'}] {r.name}")
        if not r.passed:
            print(r.evidence)
    return 0 if all(r.passed for r in results) else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="harness", description="Context harness runtime")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("audit", help="mide la capa siempre-inyectada").set_defaults(fn=cmd_audit)
    s = sub.add_parser("assemble", help="muestra el contexto ensamblado")
    s.add_argument("--task", required=True)
    s.add_argument("--paths", nargs="*", default=[])
    s.add_argument("--task-type")
    s.add_argument("--render", action="store_true")
    s.set_defaults(fn=cmd_assemble)
    s = sub.add_parser("index", help="búsqueda BM25 en docs/knowledge")
    s.add_argument("query")
    s.add_argument("--limit", type=int, default=5)
    s.set_defaults(fn=cmd_index)
    sub.add_parser("check-progress", help="valida working/progress.md").set_defaults(fn=cmd_check_progress)
    s = sub.add_parser("evals", help="corre la suite EDD")
    s.add_argument("--against", help="id de propuesta de dreaming")
    s.add_argument("--update-baseline", action="store_true")
    s.set_defaults(fn=cmd_evals)
    s = sub.add_parser("dream", help="consolidación offline")
    s.add_argument("--approve")
    s.add_argument("--apply")
    s.set_defaults(fn=cmd_dream)
    sub.add_parser("prune", help="borra transcripts vencidos").set_defaults(fn=cmd_prune)
    s = sub.add_parser("run", help="ejecuta una tarea con el bucle")
    s.add_argument("task")
    s.add_argument("--paths", nargs="*", default=[])
    s.add_argument("--task-type")
    s.add_argument("--run-id", default="cli")
    s.set_defaults(fn=cmd_run)
    s = sub.add_parser("serve", help="API + panel")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8000)
    s.set_defaults(fn=cmd_serve)
    sub.add_parser("stop-gate", help="lint + tests (gate de cierre)").set_defaults(fn=cmd_stop_gate)

    args = ap.parse_args(argv)
    try:
        cfg = load_config()
    except ConfigError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1
    return args.fn(cfg, args)


if __name__ == "__main__":
    raise SystemExit(main())
