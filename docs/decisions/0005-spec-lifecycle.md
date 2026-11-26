# 0005 — Ciclo de vida de una spec

- **Fecha:** 2026-11-26 · **Estado:** aceptada
- **Contexto:** hueco 3 — cuándo spec-first pasa a spec-anchored.
- **Decisión:** spec-first. Al merge → `specs/archive/`. El contrato que siga vigente (API, esquema) se promueve a `docs/knowledge/`; quien lo rompa en código actualiza el doc y lo verifica el validator.
- **Alternativas rechazadas:** spec-as-source (rigidez del MDD + no determinismo del LLM).
- **Cuándo revisitar:** si las specs archivadas se consultan más que el código.
