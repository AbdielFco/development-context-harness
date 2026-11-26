# 0001 — El directorio se llama `.harness/`

- **Fecha:** 2026-11-26 · **Estado:** aceptada
- **Contexto:** el README (§16, hueco 15) deja `.harness/` y `.agents/` como equivalentes.
- **Decisión:** `.harness/` es el único nombre. Son DATOS (Markdown/TOML); el código vive en `backend/src/harness/`.
- **Alternativas rechazadas:** `.agents/` (se confunde con `AGENTS.md` y con la carpeta de sub-agentes).
- **Cuándo revisitar:** si un editor exige una ruta fija para reglas/hooks.
