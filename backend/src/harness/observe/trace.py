"""Capa 6 — Observabilidad: traza JSONL por corrida, reproducible. Sin timestamps en modo determinista."""

from __future__ import annotations

import json
import time
from pathlib import Path

from ..config import Config
from ..memory.redact import redact_obj


def traces_dir(cfg: Config) -> Path:
    return cfg.harness_dir / "traces"


class Trace:
    def __init__(self, cfg: Config, run_id: str, deterministic: bool = False):
        self.path = traces_dir(cfg) / f"{run_id}.jsonl"
        self.run_id = run_id
        self.deterministic = deterministic
        self.seq = 0
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text("", encoding="utf-8")

    def emit(self, type_: str, **data) -> dict:
        self.seq += 1
        event = {"run": self.run_id, "seq": self.seq, "type": type_, **data}
        if not self.deterministic:
            event["ts"] = round(time.time(), 3)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(redact_obj(event), ensure_ascii=False, sort_keys=True) + "\n")
        return event


def read_trace(cfg: Config, run_id: str) -> list[dict]:
    p = traces_dir(cfg) / f"{Path(run_id).name}.jsonl"
    if not p.is_file():
        return []
    return [json.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]


def list_runs(cfg: Config) -> list[str]:
    d = traces_dir(cfg)
    if not d.is_dir():
        return []
    return [p.stem for p in sorted(d.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)]
