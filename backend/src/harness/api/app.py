"""API del panel: lectura de todo + dos escrituras acotadas (HITL y aprobar dreaming).

Contrato en docs/architecture/api.md. El panel (frontend/) solo habla con esto por HTTP.
"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .. import hitl
from ..assembler import assemble, audit_always_on
from ..config import Config
from ..dreaming import approve_proposal, list_proposals
from ..memory import MemoryStore, parse_progress, search_knowledge, validate_progress
from ..observe import list_runs, read_trace, summarize_run
from ..policy import load_policy


class Resolve(BaseModel):
    approved: bool


def _name(value: str) -> str:
    n = Path(value).name
    if n != value or n in ("", ".", ".."):
        raise HTTPException(400, "identificador inválido")
    return n


def create_app(cfg: Config) -> FastAPI:
    app = FastAPI(title="Context Harness", version="0.1.0")
    mem = MemoryStore(cfg)

    @app.get("/api/health")
    def health():
        return {"ok": True, "root": cfg.root.name}

    @app.get("/api/config")
    def config():
        return {"budget": vars(cfg.budget), "truncation": vars(cfg.truncation),
                "memory": vars(cfg.memory), "provider": vars(cfg.provider)}

    @app.get("/api/audit")
    def audit():
        return audit_always_on(cfg)

    @app.get("/api/assembly")
    def live_assembly(task: str = "inspección", paths: str = "", task_type: str | None = None):
        plist = [p for p in paths.split(",") if p]
        return assemble(cfg, task, plist, task_type).to_dict()

    @app.get("/api/runs")
    def runs():
        return list_runs(cfg)

    @app.get("/api/runs/{run_id}/trace")
    def trace(run_id: str):
        events = read_trace(cfg, _name(run_id))
        if not events:
            raise HTTPException(404, "corrida no encontrada")
        return {"events": events, "summary": summarize_run(events).to_dict()}

    @app.get("/api/runs/{run_id}/assembly")
    def run_assembly(run_id: str):
        for e in read_trace(cfg, _name(run_id)):
            if e["type"] == "assembly":
                return e
        raise HTTPException(404, "la corrida no tiene ensamblado")

    @app.get("/api/memory")
    def memory():
        index = mem.index.read_text(encoding="utf-8") if mem.index.is_file() else ""
        return {
            "layers": {
                "4_injected": {"index_lines": len(index.splitlines()), "limit": cfg.budget.memory_index_max_lines},
                "3_wiki": [p.name for p in mem.wiki_notes()],
                "2_working": sorted(p.name for p in mem.working.glob("*.md")) if mem.working.is_dir() else [],
                "1_transcripts": len(list(mem.transcripts.glob("*.jsonl"))) if mem.transcripts.is_dir() else 0,
            },
            "index": index,
            "max_wiki_notes": cfg.memory.max_wiki_notes,
        }

    @app.get("/api/memory/proposals")
    def proposals():
        return list_proposals(cfg)

    @app.get("/api/memory/proposals/{pid}")
    def proposal(pid: str):
        d = mem.proposals / _name(pid)
        if not d.is_dir():
            raise HTTPException(404, "propuesta no encontrada")
        changes = (d / "changes.md").read_text(encoding="utf-8") if (d / "changes.md").is_file() else ""
        return {"id": pid, "changes": changes, "approved": (d / "approval.json").is_file(),
                "notes": sorted(p.name for p in (d / "wiki").glob("*.md"))}

    @app.post("/api/dream/{pid}/approve")
    def approve(pid: str):
        try:
            approve_proposal(cfg, _name(pid), approver="panel")
        except KeyError:
            raise HTTPException(404, "propuesta no encontrada") from None
        return {"approved": True}

    @app.get("/api/specs")
    def specs():
        from ..methods import lint_spec

        out = []
        for f in sorted((cfg.harness_dir / "specs" / "active").glob("*.md")):
            text = f.read_text(encoding="utf-8")
            out.append({"name": f.name, "text": text,
                        "lint": [{"line": i.line, "message": i.message} for i in lint_spec(text)]})
        return out

    @app.get("/api/work")
    def work():
        text = mem.read_progress()
        if text is None:
            return {"progress": None}
        p = parse_progress(text)
        return {"progress": {"meta": p.meta, "sections": p.sections, "errors": validate_progress(text)}}

    @app.get("/api/policy")
    def policy():
        pol = load_policy(cfg.harness_dir / "policy.toml")
        return {"rules": [{"name": r.name, "decision": r.decision, "reason": r.reason} for r in pol.shell],
                "protected": list(pol.protected), "irreversible": list(pol.irreversible)}

    @app.get("/api/hitl")
    def hitl_list():
        return hitl.list_requests(cfg)

    @app.post("/api/hitl/{rid}")
    def hitl_resolve(rid: str, body: Resolve):
        try:
            return hitl.resolve(cfg, _name(rid), body.approved)
        except KeyError:
            raise HTTPException(404, "solicitud no encontrada") from None

    @app.get("/api/evals/latest")
    def evals_latest():
        d = cfg.harness_dir / "evals" / "reports"
        out = {}
        for name in ("latest", "baseline"):
            f = d / f"{name}.json"
            out[name] = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None
        return out

    @app.get("/api/knowledge/search")
    def knowledge(q: str, limit: int = 5):
        return [h.__dict__ for h in search_knowledge(cfg.docs_dir / "knowledge", q, min(limit, 20))]

    web = cfg.root / "frontend"
    if web.is_dir():
        app.mount("/static", StaticFiles(directory=web), name="static")

        @app.get("/")
        def index_page():
            return FileResponse(web / "index.html")

    return app
