# Contrato HTTP backend ↔ panel

Base: `/api`. JSON. El panel solo usa `frontend/js/api.js`.

| Método | Ruta | Devuelve |
|---|---|---|
| GET | `/health` | `{ok, root}` |
| GET | `/config` | presupuesto, truncado, memoria, proveedor |
| GET | `/audit` | medición de la capa siempre-inyectada y `problems[]` |
| GET | `/assembly?task=&paths=a,b&task_type=` | ensamblado en vivo (segmentos con origen, tokens, razón) |
| GET | `/runs` | ids de corridas, más recientes primero |
| GET | `/runs/{id}/trace` | `{events[], summary}` (turnos, tokens, caché, coste, gates, señales de reinicio) |
| GET | `/runs/{id}/assembly` | evento `assembly` de esa corrida |
| GET | `/memory` | capas, índice, tope de wiki |
| GET | `/memory/proposals`, `/memory/proposals/{id}` | propuestas de dreaming y su `changes.md` |
| POST | `/dream/{id}/approve` | aprobación **humana** (la otra mitad la dan los evals) |
| GET | `/specs` | specs activas + resultado del spec lint |
| GET | `/work` | `progress.md` parseado y validado |
| GET | `/policy` | reglas, ediciones protegidas, acciones irreversibles |
| GET | `/hitl` · POST `/hitl/{id}` `{approved}` | cola HITL |
| GET | `/evals/latest` | `{latest, baseline}` |
| GET | `/knowledge/search?q=&limit=` | hits BM25 `path:line` |

Escrituras permitidas: **solo** HITL y aprobar dreaming. Los identificadores se validan (`Path(x).name`) contra traversal. Cambiar un contrato exige actualizar este archivo y `tests/contract/`.
