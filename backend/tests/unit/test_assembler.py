import dataclasses

import pytest

from harness.assembler import assemble, audit_always_on
from harness.assembler.assemble import ForbiddenSourceError


def test_block_order_is_stable(repo):
    ctx = assemble(repo, "tarea", ["backend/src/harness/config.py"])
    blocks = [s.block for s in ctx.included]
    assert blocks == sorted(blocks)
    assert ctx.included[0].id == "system" and ctx.included[-1].id == "turn"


def test_static_block_has_nothing_dynamic(repo):
    """Golden: el bloque cacheable no depende de la tarea ni de las rutas (prompt caching)."""
    a = assemble(repo, "tarea uno", [])
    b = assemble(repo, "tarea dos", ["backend/src/harness/config.py", "frontend/js/api.js"])

    def static(c):
        return [(s.id, s.text) for s in c.included if s.cacheable]

    assert static(a) == static(b)
    assert all(s.cacheable for s in a.included if s.block == 1)
    assert not any(s.cacheable for s in a.included if s.block != 1)


def test_rules_activate_only_by_glob(repo):
    ids = {s.id for s in assemble(repo, "x", ["frontend/js/api.js"]).included}
    assert "rule:frontend-alpine" in ids and "rule:backend-python" not in ids


def test_forced_skill_by_task_type(repo):
    ids = {s.id for s in assemble(repo, "x", [], task_type="dreaming").included}
    assert "skill:run-dreaming" in ids


def test_forced_skill_by_glob(repo):
    ids = {s.id for s in assemble(repo, "x", [".harness/specs/active/f.md"]).included}
    assert "skill:write-spec" in ids


def test_transcripts_cannot_enter(repo):
    t = repo.harness_dir / "memory" / "transcripts" / "s.jsonl"
    with pytest.raises(ForbiddenSourceError):
        assemble(repo, "x", [], extra_sources=[t])


def test_budget_omits_and_records_reason(repo):
    tiny_budget = dataclasses.replace(repo.budget, window_tokens=1200, effective_ratio=0.5)
    tiny = dataclasses.replace(repo, budget=tiny_budget)
    ctx = assemble(tiny, "x", ["backend/src/harness/config.py"])
    assert ctx.omitted and all("presupuesto" in s.reason for s in ctx.omitted)
    assert "agents_md" in {s.id for s in ctx.included}  # lo estático nunca se omite


def test_active_spec_enters(repo):
    (repo.harness_dir / "specs" / "active" / "feat.md").write_text("# spec")
    assert "spec:feat" in {s.id for s in assemble(repo, "x", []).included}


def test_audit_passes_then_fails_when_core_grows(repo):
    assert audit_always_on(repo)["ok"]
    (repo.root / "AGENTS.md").write_text("linea\n" * 400)
    res = audit_always_on(repo)
    assert not res["ok"] and any("AGENTS.md" in p for p in res["problems"])
