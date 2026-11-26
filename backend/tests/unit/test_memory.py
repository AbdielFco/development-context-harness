import json
import os
import time

import pytest
from conftest import VALID_PROGRESS

from harness.config import Truncation
from harness.memory import (
    Bm25Index,
    MemoryStore,
    advance_progress,
    parse_progress,
    search_knowledge,
    truncate_output,
    validate_progress,
)
from harness.memory.compaction import Message, compact, needs_compaction
from harness.memory.redact import redact


def test_progress_valid():
    assert validate_progress(VALID_PROGRESS) == []


@pytest.mark.parametrize(
    ("mutate", "needle"),
    [
        (lambda t: t.replace("phase: implement", "phase: dormir"), "phase"),
        (lambda t: t.replace("## Findings", "## Hallazgos"), "Findings"),
        (lambda t: t.replace("session: 1", "session: uno"), "session"),
        (lambda t: t.replace("updated: 2026-11-26T10:00:00Z", "updated: ayer"), "updated"),
        (lambda t: t.replace("task: T-1\n", ""), "task"),
    ],
)
def test_progress_invalid(mutate, needle):
    assert any(needle in e for e in validate_progress(mutate(VALID_PROGRESS)))


def test_restart_resumes_from_remaining(repo):
    """Matar la sesión: la siguiente arranca solo desde progress.md y retoma desde Remaining."""
    store = MemoryStore(repo)
    store.write_progress(VALID_PROGRESS)
    fresh = MemoryStore(repo).read_progress()  # «sesión nueva»
    assert parse_progress(fresh).next_session == "paso a"
    nxt = advance_progress(fresh, "paso a", "2026-11-26T11:00:00Z")
    p = parse_progress(nxt)
    assert validate_progress(nxt) == []
    assert p.meta["session"] == "2" and "paso b" in p.remaining and "paso a" not in p.remaining
    assert p.next_session == "paso b"
    assert parse_progress(advance_progress(nxt, "paso b", "2026-11-26T12:00:00Z")).meta["phase"] == "done"


def test_write_progress_rejects_invalid(repo):
    with pytest.raises(ValueError):
        MemoryStore(repo).write_progress("---\ntask: x\n---\n")


CFG = Truncation()


def test_truncate_small_untouched():
    t = truncate_output("a\nb", 0, CFG)
    assert not t.truncated and "[exit_code=0]" in t.text


def test_truncate_keeps_exit_code_and_ends(tmp_path):
    out = "\n".join(f"line {i}" for i in range(1000))
    t = truncate_output(out, 7, CFG, tmp_path, "x")
    assert t.truncated and "[exit_code=7]" in t.text
    assert "line 0" in t.text and "line 999" in t.text and "line 500" not in t.text
    assert (tmp_path / "output_x.txt").read_text() == out
    assert len(t.text.splitlines()) < CFG.max_lines + 10


@pytest.mark.parametrize("pos", [0, 100, 500, 999])
def test_truncate_never_loses_traceback(pos):
    lines = [f"l{i}" for i in range(1000)]
    lines[pos] = "Traceback (most recent call last):"
    assert "Traceback" in truncate_output("\n".join(lines), 1, CFG).text


def test_redact_secrets():
    text = (
        "key sk-abcdefghijklmnopqrstu y ghp_abcdefghijklmnopqrstuvwx\n"
        "API_KEY=supersecreto\nBearer abcdefghijklmnopqrstuv"
    )
    out = redact(text)
    assert "supersecreto" not in out and "sk-abc" not in out and "ghp_" not in out
    assert "abcdefghijklmnopqrstuv" not in out
    assert out.count("[REDACTED]") >= 4


def test_transcript_is_redacted_on_write(repo):
    store = MemoryStore(repo)
    store.append_transcript("s1", {"kind": "user", "text": "mi token ghp_abcdefghijklmnopqrstuvwx"})
    raw = store.transcript_path("s1").read_text()
    assert "ghp_" not in raw and "[REDACTED]" in raw
    assert json.loads(raw)["kind"] == "user"


def test_prune_by_retention(repo):
    store = MemoryStore(repo)
    store.append_transcript("viejo", {"kind": "x"})
    store.append_transcript("nuevo", {"kind": "x"})
    # «ahora» está 31 días en el futuro; solo `nuevo` se toca en ese instante.
    future = time.time() + 31 * 86400
    os.utime(store.transcript_path("nuevo"), (future, future))
    removed = store.prune(now=future)
    assert [p.stem for p in removed] == ["viejo"]


def test_bm25_deterministic_and_ranked(tmp_path):
    k = tmp_path / "docs" / "knowledge"
    k.mkdir(parents=True)
    (k / "a.md").write_text("# Pedido\n\nUn pedido tiene líneas y un cliente.\n\n# Otro\n\nTexto aparte.")
    (k / "b.md").write_text("# Factura\n\nLa factura se emite al cobrar el pedido pedido pedido.")
    r1 = search_knowledge(k, "pedido factura")
    assert r1 == search_knowledge(k, "pedido factura")
    assert r1[0].path.endswith("b.md")
    assert search_knowledge(k, "inexistente") == []
    assert Bm25Index.from_dir(k).n == 3


def test_compaction_keeps_decisions_and_state():
    msgs = [Message("user", f"charla {i}") for i in range(10)]
    msgs[1] = Message("assistant", "DECISIÓN: usar BM25", kind="decision")
    msgs[2] = Message("tool", "x" * 10_000, kind="tool_output")
    out = compact(msgs, lambda ms: f"resumen de {len(ms)}", keep_last=2)
    texts = " ".join(m.content for m in out)
    assert "DECISIÓN: usar BM25" in texts and "x" * 100 not in texts and out[-1].content == "charla 9"
    assert needs_compaction([Message("u", "a" * 4000)], 1000, 0.65)
