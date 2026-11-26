"""Retrieval BM25 en memoria sobre Markdown (ADR 0003): stdlib, determinista, sin índice en disco."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

K1, B = 1.5, 0.75
_TOKEN = re.compile(r"[a-záéíóúüñ0-9_]+", re.I)


def tokenize(text: str) -> list[str]:
    return [t.lower() for t in _TOKEN.findall(text)]


@dataclass(frozen=True)
class Hit:
    path: str
    line: int
    score: float
    snippet: str


@dataclass(frozen=True)
class _Doc:
    path: str
    first_line: int
    text: str
    tokens: tuple[str, ...]


class Bm25Index:
    """Un 'documento' por chunk (bloque separado por línea en blanco) para devolver path:line."""

    def __init__(self, docs: list[_Doc]):
        self.docs = docs
        self.n = len(docs)
        self.avg = (sum(len(d.tokens) for d in docs) / self.n) if self.n else 0.0
        df: Counter[str] = Counter()
        for d in docs:
            df.update(set(d.tokens))
        self.df = df

    @classmethod
    def from_dir(cls, root: Path, base: Path | None = None) -> Bm25Index:
        base = base or root
        docs: list[_Doc] = []
        for f in sorted(root.rglob("*.md")):
            rel = f.relative_to(base).as_posix()
            chunk: list[str] = []
            start = 1
            for i, line in enumerate(f.read_text(encoding="utf-8").splitlines() + [""], start=1):
                if line.strip():
                    if not chunk:
                        start = i
                    chunk.append(line)
                elif chunk and not all(ln.lstrip().startswith("#") for ln in chunk):
                    text = "\n".join(chunk)
                    docs.append(_Doc(rel, start, text, tuple(tokenize(f"{rel} {text}"))))
                    chunk = []
                # un encabezado solo se queda unido al párrafo que le sigue
        return cls(docs)

    def search(self, query: str, limit: int = 5) -> list[Hit]:
        q = tokenize(query)
        hits: list[Hit] = []
        for d in self.docs:
            tf = Counter(d.tokens)
            score = 0.0
            for term in q:
                if term not in tf:
                    continue
                idf = math.log(1 + (self.n - self.df[term] + 0.5) / (self.df[term] + 0.5))
                num = tf[term] * (K1 + 1)
                den = tf[term] + K1 * (1 - B + B * len(d.tokens) / (self.avg or 1))
                score += idf * num / den
            if score > 0:
                hits.append(Hit(d.path, d.first_line, round(score, 6), d.text.splitlines()[0][:160]))
        hits.sort(key=lambda h: (-h.score, h.path, h.line))  # desempate estable → determinista
        return hits[:limit]


def search_knowledge(knowledge_dir: Path, query: str, limit: int = 5) -> list[Hit]:
    if not knowledge_dir.is_dir():
        return []
    return Bm25Index.from_dir(knowledge_dir, base=knowledge_dir.parent.parent).search(query, limit)
