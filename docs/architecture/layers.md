# Las seis capas → módulos

El runtime vive en `backend/src/harness/`. `.harness/` son los datos que ese código lee y escribe.

| Capa | Módulo | Responsabilidad | Salida verificable |
|---|---|---|---|
| 1 Ingesta y estado | `ingest/` | `Snapshot` inmutable: árbol, `git status`, **nombres** de env (de `.env.example`), spec activa, work files. | `Snapshot` |
| 2 Ensamblador | `assembler/` | Arma el prompt por orden de estabilidad, aplica presupuesto y registra qué se incluyó u omitió. | `AssembledContext.segments[]` |
| 3 Memoria y compactación | `memory/` | Store de 4 capas, contrato de `progress.md`, truncado, redacción, BM25, compactación, reinicio. | tests `test_memory.py` |
| 4 Bucle y tooling | `loop/` | pensar → herramienta → observar; policy → herramienta → truncado → traza; sub-agentes y reinicio por subtarea. | evento por iteración |
| 5 Verificación | `verify/`, `policy/`, `methods/` | Gates deterministas, judge calibrado, HITL, spec lint, router de tamaño. | `GateResult` |
| 6 Observabilidad | `observe/` | Traza JSONL por corrida, coste, señales de reinicio. | traza JSONL reproducible (test) |
| — EDD | `evals/` | Suite de casos reales, pass@1, pass^k, coste/tarea, regresión vs `baseline.json`. | exit code ≠ 0 si regresa |
| — Aprendizaje | `dreaming/` | Consolidación offline → propuesta; doble aprobación. | `proposals/<id>/` |
| — Superficie | `api/`, `cli.py` | FastAPI para el panel; CLI `harness`. | `docs/architecture/api.md` |

## Límites

- `policy/` es **stdlib pura** (la cargan los hooks sin venv).
- `backend/` y `frontend/` no se importan; se hablan por HTTP.
- Proveedores intercambiables (`loop/providers/`): `fake` (tests/evals) y `anthropic` (extra opcional).
- Lo determinista (software) está separado de lo probabilístico (modelo): ver README §15.5.
