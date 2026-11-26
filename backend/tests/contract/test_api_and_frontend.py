import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from harness import hitl
from harness.api import create_app
from harness.loop import FakeProvider, run_task
from harness.loop.providers.base import ModelResponse, ToolCall

REAL = Path(__file__).resolve().parents[3]


@pytest.fixture()
def client(repo):
    script = [ModelResponse(text="a", tool_calls=[ToolCall("c", "bash", {"command": "git push"})]),
              ModelResponse(text="b")]
    run_task(repo, FakeProvider(script), "tarea", ["backend/x.py"], run_id="demo", deterministic=True)
    return TestClient(create_app(repo))


@pytest.mark.parametrize(
    "url",
    ["/api/health", "/api/config", "/api/audit", "/api/runs", "/api/memory", "/api/specs", "/api/work",
     "/api/policy", "/api/hitl", "/api/evals/latest", "/api/memory/proposals",
     "/api/assembly?task=x&paths=backend/a.py"],
)
def test_endpoints_ok(client, url):
    assert client.get(url).status_code == 200


def test_trace_and_assembly_tokens_match(client):
    tr = client.get("/api/runs/demo/trace").json()
    asm = client.get("/api/runs/demo/assembly").json()
    assert tr["summary"]["gate_blocks"] == 1
    assert asm["total_tokens"] == sum(s["tokens"] for s in asm["segments"] if s["included"])


def test_hitl_flow(client, repo):
    rid = hitl.list_requests(repo)[0]["id"]
    assert client.post(f"/api/hitl/{rid}", json={"approved": True}).json()["status"] == "approved"
    assert client.post("/api/hitl/nope", json={"approved": True}).status_code == 404


def test_path_traversal_rejected(client):
    assert client.get("/api/runs/..%2f..%2fetc/trace").status_code in (400, 404)
    assert client.post("/api/dream/..%2fx/approve").status_code in (400, 404)


def test_knowledge_search(client, repo):
    (repo.docs_dir / "knowledge" / "a.md").write_text("# Pedido\n\nUn pedido tiene líneas.")
    hits = client.get("/api/knowledge/search?q=pedido").json()
    assert hits and hits[0]["path"].endswith("a.md")


def test_frontend_fetch_only_in_api_js():
    """Contrato de arquitectura: todo `fetch` vive en js/api.js."""
    offenders = [
        f.name for f in (REAL / "frontend" / "js").rglob("*.js")
        if f.name != "api.js" and re.search(r"\bfetch\s*\(", f.read_text())
    ]
    assert offenders == []
    assert not re.search(r"\bfetch\s*\(", (REAL / "frontend" / "index.html").read_text())


def test_frontend_has_no_cdn_dependency():
    html = (REAL / "frontend" / "index.html").read_text()
    assert "http://" not in html and "cdn." not in html
    assert (REAL / "frontend" / "vendor" / "alpine.min.js").is_file()
