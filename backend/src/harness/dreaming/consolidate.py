"""Dreaming (README §13): consolidación OFFLINE. Propone una wiki nueva; NUNCA muta la viva.

Reglas (hueco 4):
  promover : nota vista en ≥ N sesiones distintas y no contradicha.
  borrar   : nota existente contradicha por evidencia posterior.
  fusionar : notas con texto normalizado idéntico.
  tope     : `max_wiki_notes`; se descarta lo de menor respaldo («menos es mejor»).
Aplicar exige DOS aprobaciones: evals sin regresión + humano.
"""

from __future__ import annotations

import json
import re
import shutil
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from ..config import Config
from ..memory import MemoryStore

MAX_TRANSCRIPTS = 100


def _norm(text: str) -> str:
    return re.sub(r"\W+", " ", text.lower()).strip()


def _slug(key: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", key.lower()).strip("-") or "nota"


@dataclass
class Proposal:
    id: str
    path: Path
    promoted: list[str] = field(default_factory=list)
    deleted: list[str] = field(default_factory=list)
    merged: list[str] = field(default_factory=list)
    dropped_cap: list[str] = field(default_factory=list)
    kept: list[str] = field(default_factory=list)

    @property
    def changed(self) -> bool:
        return bool(self.promoted or self.deleted or self.merged or self.dropped_cap)


def _read_notes(mem: MemoryStore) -> dict[str, str]:
    return {p.stem: p.read_text(encoding="utf-8").strip() for p in mem.wiki_notes()}


def consolidate(cfg: Config, proposal_id: str | None = None) -> Proposal:
    mem = MemoryStore(cfg)
    sessions: dict[str, set[str]] = defaultdict(set)
    texts: dict[str, str] = {}
    contradicted: set[str] = set()
    files = sorted(mem.transcripts.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    for f in files[:MAX_TRANSCRIPTS] if mem.transcripts.is_dir() else []:
        for ev in mem.read_transcript(f.stem):
            if ev.get("kind") != "note" or "key" not in ev:
                continue
            key = _slug(ev["key"])
            sessions[key].add(f.stem)
            texts[key] = ev.get("text", texts.get(key, ""))
            contradicted.update(_slug(k) for k in ev.get("contradicts", []))

    current = _read_notes(mem)
    pid = proposal_id or datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    out = mem.proposals / pid
    prop = Proposal(pid, out)
    result: dict[str, tuple[str, int]] = {}      # key → (texto, respaldo)

    for key, text in current.items():
        if key in contradicted:
            prop.deleted.append(key)
        else:
            result[key] = (text, len(sessions.get(key, ())) or 1)
            prop.kept.append(key)
    for key, sess in sessions.items():
        if key in contradicted or key in current:
            continue
        if len(sess) >= cfg.memory.promote_min_sessions:
            result[key] = (texts[key], len(sess))
            prop.promoted.append(key)

    seen: dict[str, str] = {}
    for key in sorted(result):
        n = _norm(result[key][0])
        if n in seen:
            prop.merged.append(f"{key} → {seen[n]}")
            del result[key]
        else:
            seen[n] = key
    if len(result) > cfg.memory.max_wiki_notes:
        ranked = sorted(result, key=lambda k: (-result[k][1], k))
        for key in ranked[cfg.memory.max_wiki_notes :]:
            prop.dropped_cap.append(key)
            del result[key]
            if key in prop.promoted:
                prop.promoted.remove(key)

    (out / "wiki").mkdir(parents=True, exist_ok=True)
    for key, (text, _) in result.items():
        (out / "wiki" / f"{key}.md").write_text(text + "\n", encoding="utf-8")
    lines = [f"# Propuesta {pid}", "", f"transcripts leídos: {min(len(files), MAX_TRANSCRIPTS)}", ""]
    for title, items in (("Promovidas", prop.promoted), ("Borradas (contradichas)", prop.deleted),
                         ("Fusionadas", prop.merged), ("Descartadas por tope", prop.dropped_cap),
                         ("Sin cambios", prop.kept)):
        lines += [f"## {title}", *(f"- {i}" for i in items or ["—"]), ""]
    (out / "changes.md").write_text("\n".join(lines), encoding="utf-8")
    return prop


def list_proposals(cfg: Config) -> list[str]:
    d = MemoryStore(cfg).proposals
    return sorted(p.name for p in d.iterdir() if p.is_dir()) if d.is_dir() else []


def approve_proposal(cfg: Config, proposal_id: str, approver: str = "human") -> None:
    d = MemoryStore(cfg).proposals / Path(proposal_id).name
    if not d.is_dir():
        raise KeyError(proposal_id)
    (d / "approval.json").write_text(
        json.dumps({"approved": True, "by": approver, "at": datetime.now(UTC).isoformat()}), encoding="utf-8")


def apply_proposal(cfg: Config, proposal_id: str, evals_ok: bool) -> Path:
    """Reemplaza `wiki/` solo con las dos aprobaciones. Deja respaldo en la propuesta."""
    mem = MemoryStore(cfg)
    d = mem.proposals / Path(proposal_id).name
    if not (d / "wiki").is_dir():
        raise KeyError(proposal_id)
    if not evals_ok:
        raise PermissionError("evals con regresión: la propuesta no entra")
    if not (d / "approval.json").is_file():
        raise PermissionError("falta aprobación humana (harness dream --approve <id>)")
    backup = d / "previous"
    if backup.exists():
        shutil.rmtree(backup)
    if mem.wiki.is_dir():
        shutil.copytree(mem.wiki, backup)
        shutil.rmtree(mem.wiki)
    shutil.copytree(d / "wiki", mem.wiki)
    return mem.wiki
