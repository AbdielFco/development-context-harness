import dataclasses

import pytest

from harness.evals import compare, run_evals
from harness.methods import lint_spec, route_task
from harness.observe import restart_signals, summarize_run
from harness.verify import Judge, calibrate, run_gate, stop_gate

GOOD = "- GIVEN a WHEN b THEN c verify: `pytest -q` → exit 0"


def test_spec_lint_accepts_good_and_rejects_weak():
    assert lint_spec(GOOD) == []
    weak = [
        "- GIVEN a WHEN b THEN c",
        "- GIVEN a WHEN b THEN c verify: `pytest`",
        "- GIVEN a WHEN b THEN funciona correctamente verify: `x` → exit 0",
        "- GIVEN a WHEN b THEN c verify: `ls f` → exit 0",
        "- GIVEN a WHEN b THEN c verify: judge",
        "texto",
    ]
    for w in weak:
        assert lint_spec(w), w


@pytest.mark.parametrize(
    ("paths", "lines", "lane", "artifact"),
    [
        (["docs/a.md"], 4, "fast", "none"),
        (["backend/x.py"], 10, "normal", "light-plan"),
        (["a.py"] * 5, 80, "normal", "full-spec"),
        ([], 0, "normal", "light-plan"),
        (["docs/a.md"], 500, "normal", "full-spec"),
    ],
)
def test_router(paths, lines, lane, artifact):
    r = route_task(paths, lines)
    assert (r.lane, r.artifact) == (lane, artifact)
    assert r.human_approval == (artifact == "full-spec")


def test_restart_signals():
    ev = [{"type": "user_question", "text": "q"}, {"type": "user_question", "text": "q"}]
    assert "pregunta repetida" in restart_signals(ev)
    assert "dos correcciones" in restart_signals([{"type": "correction"}] * 2)
    reads = [{"type": "tool_call", "tool": "read_file"}] * 11
    assert "más de 10 lecturas sin escribir" in restart_signals(reads)
    assert restart_signals(reads[:5] + [{"type": "tool_call", "tool": "edit_file"}] + reads[:5]) == []


def test_summarize_run_cost_and_cache():
    ev = [
        {"type": "model_call", "tokens_in": 1000, "tokens_out": 100, "tokens_cached": 800},
        {"type": "tool_call", "tool": "bash"},
        {"type": "gate", "decision": "ask"},
    ]
    s = summarize_run(ev)
    assert (s.turns, s.tool_calls, s.gate_blocks) == (1, 1, 1)
    uncached = summarize_run([{"type": "model_call", "tokens_in": 1000, "tokens_out": 100}])
    assert s.cost_usd < uncached.cost_usd


def test_gate_pass_fail_and_stop_gate(repo):
    assert run_gate(repo, "ok", "true").passed
    bad = run_gate(repo, "bad", "echo boom; exit 3")
    assert not bad.passed and "exit_code=3" in bad.evidence
    cfg = dataclasses.replace(repo, verify=dataclasses.replace(repo.verify, test_cmd="exit 1", lint_cmd="true"))
    assert [r.passed for r in stop_gate(cfg)] == [True, False]


def test_judge_needs_calibration_to_gate(tmp_path):
    rub, cal = tmp_path / "r.md", tmp_path / "c.jsonl"
    rub.write_text("sé amable")
    cal.write_text('{"output":"hola","human":"PASS"}\n{"output":"grosero","human":"FAIL"}\n')
    good = calibrate(rub, cal, lambda r, o: "FAIL" if "grosero" in o else "PASS")
    bad = calibrate(rub, cal, lambda r, o: "PASS")
    assert good.agreement == 1.0 and good.can_gate(0.8)
    assert bad.agreement == 0.5 and not bad.can_gate(0.8)
    assert not Judge("r", lambda r, o: "PASS").can_gate(0.1)  # sin calibrar nunca bloquea
    with pytest.raises(ValueError):
        Judge("r", lambda r, o: "quizá").evaluate("x")


def test_evals_regression_detection(repo):
    report = run_evals(repo)
    assert report.pass_at_1 == 1.0 and report.pass_k == 1.0 and report.n >= 40
    assert compare(repo, report, report.to_dict()) == []
    baseline = report.to_dict()
    report.cases[0].passed = False
    report.pass_at_1 = 0.9
    fails = compare(repo, report, baseline)
    assert any("pass@1" in f for f in fails) and any("regresión" in f for f in fails)
    report.pass_at_1, report.cases[0].passed, report.cost_per_resolved = 1.0, True, 0.01
    assert any("coste" in f for f in compare(repo, report, baseline | {"cost_per_resolved": 0.0001}))
