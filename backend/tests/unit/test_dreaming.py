import dataclasses

import pytest

from harness.dreaming import apply_proposal, approve_proposal, consolidate
from harness.memory import MemoryStore


def seed(cfg, sessions):
    store = MemoryStore(cfg)
    for sid, events in sessions.items():
        for ev in events:
            store.append_transcript(sid, {"kind": "note", **ev})
    return store


def note(key, text="texto"):
    return {"key": key, "text": text}


def test_promotes_only_with_enough_sessions(repo):
    seed(repo, {"s1": [note("usar-rg", "usar ripgrep")], "s2": [note("usar-rg", "usar ripgrep")],
                "s3": [note("usar-rg", "usar ripgrep"), note("una-vez", "x")]})
    p = consolidate(repo, "p1")
    assert p.promoted == ["usar-rg"] and (p.path / "wiki" / "usar-rg.md").is_file()
    assert not (p.path / "wiki" / "una-vez.md").exists()


def test_never_mutates_live_wiki(repo):
    before = {p.name: p.read_text() for p in MemoryStore(repo).wiki_notes()}
    seed(repo, {f"s{i}": [note("nueva", "algo")] for i in range(3)})
    consolidate(repo, "p2")
    assert {p.name: p.read_text() for p in MemoryStore(repo).wiki_notes()} == before


def test_contradicted_note_is_deleted_and_duplicates_merged(repo):
    wiki = MemoryStore(repo).wiki
    (wiki / "vieja.md").write_text("Regla vieja")
    (wiki / "dup-a.md").write_text("Mismo texto")
    (wiki / "dup-b.md").write_text("mismo   TEXTO")
    seed(repo, {"s1": [{"key": "nueva", "text": "x", "contradicts": ["vieja"]}]})
    p = consolidate(repo, "p3")
    assert "vieja" in p.deleted and not (p.path / "wiki" / "vieja.md").exists()
    assert len(p.merged) == 1


def test_cap_keeps_best_supported(repo):
    cfg = dataclasses.replace(repo, memory=dataclasses.replace(repo.memory, max_wiki_notes=2, promote_min_sessions=1))
    for f in MemoryStore(cfg).wiki_notes():
        f.unlink()
    seed(cfg, {
        "s1": [note("a", "uno"), note("b", "dos"), note("c", "tres")],
        "s2": [note("a", "uno"), note("b", "dos")],
        "s3": [note("a", "uno")],
    })
    p = consolidate(cfg, "p4")
    kept = sorted(f.stem for f in (p.path / "wiki").glob("*.md"))
    assert kept == ["a", "b"] and p.dropped_cap == ["c"]


def test_apply_requires_both_approvals(repo):
    seed(repo, {f"s{i}": [note("nueva", "algo")] for i in range(3)})
    p = consolidate(repo, "p5")
    with pytest.raises(PermissionError, match="humana"):
        apply_proposal(repo, p.id, evals_ok=True)
    approve_proposal(repo, p.id)
    with pytest.raises(PermissionError, match="evals"):
        apply_proposal(repo, p.id, evals_ok=False)
    apply_proposal(repo, p.id, evals_ok=True)
    assert (MemoryStore(repo).wiki / "nueva.md").is_file() and (p.path / "previous").is_dir()
