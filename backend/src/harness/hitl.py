"""Cola HITL (human-in-the-loop): las decisiones `ask` quedan pendientes hasta que un humano responde."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .config import Config


def _dir(cfg: Config) -> Path:
    return cfg.harness_dir / "hitl"


def request_id(kind: str, subject: str) -> str:
    return hashlib.sha256(f"{kind}\0{subject}".encode()).hexdigest()[:12]


def status(cfg: Config, kind: str, subject: str) -> str | None:
    f = _dir(cfg) / f"{request_id(kind, subject)}.json"
    return json.loads(f.read_text(encoding="utf-8"))["status"] if f.is_file() else None


def request(cfg: Config, kind: str, subject: str, reason: str) -> str:
    """Crea (idempotente) una solicitud pendiente y devuelve su id."""
    rid = request_id(kind, subject)
    f = _dir(cfg) / f"{rid}.json"
    if not f.is_file():
        _dir(cfg).mkdir(parents=True, exist_ok=True)
        f.write_text(
            json.dumps({"id": rid, "kind": kind, "subject": subject, "reason": reason, "status": "pending"},
                       ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return rid


def resolve(cfg: Config, rid: str, approved: bool) -> dict:
    f = _dir(cfg) / f"{Path(rid).name}.json"
    if not f.is_file():
        raise KeyError(rid)
    data = json.loads(f.read_text(encoding="utf-8"))
    data["status"] = "approved" if approved else "denied"
    f.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def list_requests(cfg: Config) -> list[dict]:
    if not _dir(cfg).is_dir():
        return []
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(_dir(cfg).glob("*.json"))]
