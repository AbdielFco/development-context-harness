---
name: run-dreaming
description: Correr la consolidación offline de memoria y revisar/aprobar una propuesta.
---
# Dreaming

1. `harness dream` → crea `memory/proposals/<id>/` (no toca `wiki/`).
2. Revisa `changes.md` (promovidas, borradas, fusionadas, descartadas por tope).
3. `harness evals --against <id>` debe quedar sin regresión.
4. `harness dream --approve <id>` (humano) y luego `harness dream --apply <id>`.
