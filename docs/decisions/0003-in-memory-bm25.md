# 0003 — Retrieval BM25 en memoria, sin embeddings

- **Fecha:** 2026-11-26 · **Estado:** aceptada
- **Contexto:** buscar en `docs/knowledge` y `wiki/` devolviendo `path:line`.
- **Decisión:** BM25 (k1=1.5, b=0.75) sobre chunks (bloques separados por línea en blanco), construido en cada llamada; stdlib; desempate estable ⇒ determinista. Sin índice en disco que se desfase.
- **Alternativas rechazadas:** embeddings (dependencia, deriva, no determinista); `grep` solo (sin ranking).
- **Cuándo revisitar:** corpus de miles de documentos, o consultas que ya no usan las palabras de los docs.
