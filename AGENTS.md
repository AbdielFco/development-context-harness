# AGENTS.md — núcleo del harness (capa 4, siempre inyectado)

Monorepo: **backend Python** (`backend/src/harness`) + **panel Alpine.js** (`frontend/`) + el harness
que gobierna el repo (`.harness/`). Este archivo es corto a propósito (<150 líneas). El detalle vive en
`docs/` y `.harness/`. Una línea entra aquí solo si evita más tokens de los que cuesta.

## Comandos

| Qué | Comando |
|---|---|
| Check de sesión | `./scripts/init.sh` (un `[FAIL]` detiene la sesión) |
| Tests | `make test` |
| Lint | `make lint` |
| Presupuesto del núcleo | `make audit` |
| Evals (EDD) | `make evals` |
| Buscar en knowledge | `uv run --project backend harness index "<consulta>"` |
| Panel + API | `make dev` → http://127.0.0.1:8000 |

## Reglas críticas (las impone un hook; esto solo las nombra)

- No leer `.env` ni secretos. Los nombres están en `.env.example`.
- Commit y push **solo con orden explícita** y tras `PASS` del reviewer.
- No editar `.harness/policy.toml`, `.harness/hooks/`, `harness.toml` ni `backend/src/harness/policy/` sin sí humano.
- `backend/` y `frontend/` no se importan: solo HTTP (`docs/architecture/api.md`).
- Todo `fetch` del frontend pasa por `frontend/js/api.js`.
- Python: tipado, sin `print` en librería (solo `cli.py`), sin `except:` desnudo, stdlib en `policy/`.
- Sin dependencias nuevas sin sí humano (`uv add` pide confirmación).

## Cómo se trabaja

1. `./scripts/init.sh`.
2. Leer o crear `docs/work/<TICKET>.md` (memoria de tarea) y `.harness/memory/working/progress.md`.
3. Tamaño: cambio chico → `light-plan.md`. Mediano/grande → `full-spec.md` + aprobación humana.
4. Pipeline: planner (solo lectura) → humano aprueba → test-writer (rojo) → implementer (mínimo) →
   validator → reviewer (diff vs plan). Agentes en `.harness/agents/`.
5. Cierre: aplicar context gaps, ADR si hubo decisión, resumen al PR, borrar el work file.

## Context gaps (el aprendizaje del harness)

Cada reporte nombra la capa que faltó: `agents_md` (comando o permiso), `skill` (cómo se escribe/prueba
este código) o `knowledge` (qué significa un dato). Nunca se "arregla" metiendo una regla del proyecto en
el prompt de un agente. Si el modelo incumple una instrucción repetidamente, **se convierte en hook**.

## Índice (cargar bajo demanda)

- Memoria consolidada: `.harness/memory/index.md`
- Reglas por ruta: `.harness/rules/` (se activan por glob)
- Skills: `.harness/skills/*/SKILL.md` (catálogo en el índice de skills)
- Arquitectura: `docs/architecture/` · Decisiones: `docs/decisions/` · Hechos: `docs/knowledge/`
- Base conceptual: `docs/knowledge-base.md` · Plan: `docs/plan-implementacion.md`
