"""Store de las 4 capas de memoria de Anthropic (README §13) sobre el filesystem."""

from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from pathlib import Path

from ..config import Config
from .progress import validate_progress
from .redact import redact_obj


class MemoryStore:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.base = cfg.harness_dir / "memory"
        self.index = self.base / "index.md"                # capa 4
        self.wiki = self.base / "wiki"                     # capa 3
        self.working = self.base / "working"               # capa 2
        self.transcripts = self.base / "transcripts"       # capa 1
        self.proposals = self.base / "proposals"
        self.artifacts = self.working / "artifacts"

    # --- capa 2 ---
    @property
    def progress_path(self) -> Path:
        return self.working / "progress.md"

    def read_progress(self) -> str | None:
        return self.progress_path.read_text(encoding="utf-8") if self.progress_path.is_file() else None

    def write_progress(self, text: str) -> None:
        errors = validate_progress(text)
        if errors:
            raise ValueError("progress.md inválido: " + "; ".join(errors))
        self.working.mkdir(parents=True, exist_ok=True)
        self.progress_path.write_text(text, encoding="utf-8")

    # --- capa 3 ---
    def wiki_notes(self) -> list[Path]:
        return sorted(self.wiki.glob("*.md")) if self.wiki.is_dir() else []

    # --- capa 1 ---
    def transcript_path(self, session_id: str) -> Path:
        return self.transcripts / f"{session_id}.jsonl"

    def append_transcript(self, session_id: str, event: dict) -> None:
        self.transcripts.mkdir(parents=True, exist_ok=True)
        record = redact_obj({"ts": datetime.now(UTC).isoformat(), **event})
        with self.transcript_path(session_id).open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    def read_transcript(self, session_id: str) -> list[dict]:
        p = self.transcript_path(session_id)
        if not p.is_file():
            return []
        return [json.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]

    def prune(self, now: float | None = None) -> list[Path]:
        """Borra transcripts más viejos que la retención configurada."""
        now = now if now is not None else time.time()
        limit = self.cfg.memory.transcript_retention_days * 86400
        removed = []
        for f in self.transcripts.glob("*.jsonl") if self.transcripts.is_dir() else []:
            if now - f.stat().st_mtime > limit:
                f.unlink()
                removed.append(f)
        return removed
