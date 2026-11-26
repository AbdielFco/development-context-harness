from conftest import VALID_PROGRESS

from harness import hitl
from harness.loop import FakeProvider, run_task
from harness.loop.providers.base import ModelResponse, ToolCall
from harness.loop.subagent import Report, enforce_budget
from harness.loop.subtasks import run_subtasks
from harness.memory import MemoryStore, parse_progress

RM = "r" + "m"


def tc(name, **args):
    return ToolCall("c1", name, args)


def tool_msgs(prov, call_idx=1):
    return [str(m.get("content")) for m in prov.calls[call_idx]["messages"] if m["role"] == "tool"]


def test_simple_run_traces_and_transcribes(repo):
    res = run_task(repo, FakeProvider([ModelResponse(text="hola")]), "di hola", run_id="r1", deterministic=True)
    assert res.stopped == "done" and res.final_text == "hola"
    kinds = [e["type"] for e in res.events]
    assert kinds[0] == "assembly" and "model_call" in kinds
    assert [e["kind"] for e in MemoryStore(repo).read_transcript("r1")] == ["user", "assistant"]


def test_static_block_goes_to_system_and_cached_on_second_call(repo):
    prov = FakeProvider([ModelResponse(text="a", tool_calls=[tc("bash", command="echo hi")]), ModelResponse(text="b")])
    res = run_task(repo, prov, "x", run_id="r2", deterministic=True)
    assert "AGENTS.md" in prov.calls[0]["system"]
    calls = [e for e in res.events if e["type"] == "model_call"]
    assert calls[0]["tokens_cached"] == 0 and calls[1]["tokens_cached"] > 0


def test_tool_runs_and_output_returns_to_model(repo):
    prov = FakeProvider([ModelResponse(text="a", tool_calls=[tc("bash", command="echo hola-mundo")]),
                         ModelResponse(text="fin")])
    run_task(repo, prov, "x", run_id="r3", deterministic=True)
    assert any("hola-mundo" in m for m in tool_msgs(prov))


def test_ask_is_blocked_and_queued_for_human(repo):
    prov = FakeProvider([ModelResponse(text="c", tool_calls=[tc("bash", command="git commit -m x")]),
                         ModelResponse(text="espero")])
    res = run_task(repo, prov, "x", run_id="r4", deterministic=True)
    assert len(res.blocked) == 1
    pending = hitl.list_requests(repo)
    assert pending[0]["status"] == "pending" and pending[0]["subject"] == "git commit -m x"
    assert any("pendiente de aprobación" in m for m in tool_msgs(prov))


def test_approved_ask_passes_through(repo):
    rid = hitl.request(repo, "bash", "echo git commit", "test")  # contiene git…commit → ask
    hitl.resolve(repo, rid, True)
    prov = FakeProvider([ModelResponse(text="c", tool_calls=[tc("bash", command="echo git commit")]),
                         ModelResponse(text="ok")])
    assert run_task(repo, prov, "x", run_id="r5", deterministic=True).blocked == []


def test_deny_is_never_overridable(repo):
    cmd = f"{RM} -rf /"
    hitl.resolve(repo, hitl.request(repo, "bash", cmd, "x"), True)
    prov = FakeProvider([ModelResponse(text="c", tool_calls=[tc("bash", command=cmd)]), ModelResponse(text="no")])
    assert len(run_task(repo, prov, "x", run_id="r6", deterministic=True).blocked) == 1


def test_path_escape_is_a_tool_error(repo):
    prov = FakeProvider([ModelResponse(text="c", tool_calls=[tc("read_file", path="../../etc/passwd")]),
                         ModelResponse(text="no")])
    run_task(repo, prov, "x", run_id="r7", deterministic=True)
    assert any("fuera del repo" in m for m in tool_msgs(prov))


def test_big_output_is_truncated_and_offloaded(repo):
    prov = FakeProvider([ModelResponse(text="c", tool_calls=[tc("bash", command="seq 1 2000")]),
                         ModelResponse(text="k")])
    run_task(repo, prov, "x", run_id="r8", deterministic=True)
    msg = tool_msgs(prov)[0]
    assert "[exit_code=0]" in msg and "salida completa" in msg and len(msg.splitlines()) < 120
    assert list(MemoryStore(repo).artifacts.glob("output_*.txt"))


def test_deterministic_trace_is_reproducible(repo):
    def once():
        prov = FakeProvider([ModelResponse(text="a", tool_calls=[tc("bash", command="echo hi")]),
                             ModelResponse(text="b")])
        run_task(repo, prov, "x", run_id="rep", deterministic=True)
        return (repo.harness_dir / "traces" / "rep.jsonl").read_text()

    assert once() == once()


def test_subtasks_restart_clean_and_advance_progress(repo):
    store = MemoryStore(repo)
    store.write_progress(VALID_PROGRESS)
    provs = []

    def factory(i):
        provs.append(FakeProvider([ModelResponse(text=f"hecho {i}")]))
        return provs[-1]

    results = run_subtasks(repo, factory, ["paso a", "paso b"], deterministic=True)
    assert len(results) == 2
    second = str(provs[1].calls[0]["messages"])  # la ventana 2 NO contiene el chat de la 1
    assert "hecho 1" not in second and "Done" in second
    final = parse_progress(store.read_progress())
    assert final.meta["phase"] == "done" and final.meta["session"] == "3"


def test_subagent_report_budget():
    r = Report("PASS", "ok", [f"hallazgo largo número {i} " * 5 for i in range(50)], "knowledge")
    out = enforce_budget(r, 120)
    assert len(out.findings) < 50 and "omitidos" in out.findings[-1]
