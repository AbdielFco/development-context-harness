# Plan de implementación — Context Harness (monorepo Python + Alpine.js)

Plan para construir un context harness completo y profesional según [knowledge-base.md](knowledge-base.md) (seis capas, memoria de 4 capas, SDD/PDD/ODD/EDD, hooks, sub-agentes, dreaming) y tomando como referencia [reference-implementation.md](reference-implementation.md) (pipeline planner → test-writer → implementer → validator → reviewer, `init.sh`, gates, knowledge BM25, context gaps).

Los umbrales numéricos (40–50 %, 15–20 %, 60–70 %, <150 líneas…) son heurísticas del README. Aquí van como **configuración medible** (`harness.toml`), no como verdades.

---

## 1. Qué se construye (dos cosas, un repo)

| | Qué es | Dónde |
|---|---|---|
| **A. El harness que gobierna este repo** | Estructura `.harness/` + `AGENTS.md` que hacen que cualquier agente (Claude Code, Cursor…) trabaje bien aquí. Es el *dogfooding*. | raíz + `.harness/` |
| **B. El runtime del harness** | Software que implementa las 6 capas: ensambla contexto, gestiona memoria, corre el bucle, verifica, mide. Backend Python + panel Alpine.js para inspeccionarlo. | `backend/` + `frontend/` |

B implementa lo que A describe. El panel muestra exactamente lo que el README llama “poder inspeccionar cada byte que entra al modelo”.

### Supuestos (corrígelos si no aplican)

1. El producto es el **runtime + panel de inspección**, no un SaaS de negocio. No hay dominio (no CONEP, no pagos).
2. Idioma: docs y knowledge en español; nombres de archivo, código y `AGENTS.md` en inglés (misma convención que el backend CONEP).
3. Motor: **bucle propio de ~300 líneas** sobre el SDK de Anthropic con adaptador de proveedor, más un `FakeProvider` determinista para tests. LangGraph/Temporal quedan fuera hasta cumplir el criterio de la sección 9.

---

## 2. Decisiones que cierran huecos del README (§16)

| Hueco | Decisión | Fase |
|---|---|---|
| 15 Nombre del directorio | `.harness/` (único). `.agents/` no se usa. | 0 |
| 6 Motor | Bucle propio en `backend/harness/loop/`. El panel y la CLI lo invocan. | 3 |
| 9 Contrato de `progress.md` | Frontmatter YAML + secciones obligatorias, validado por esquema (ver §6.1). | 2 |
| 10 Truncado | Por defecto: 40 primeras + 20 últimas líneas, siempre se conserva exit code y todo bloque que contenga `error`/`Traceback`; el resto va a `working/artifacts/output_<id>.txt` (ver §6.2). | 3 |
| 14 Transcripts | JSONL local en `.harness/memory/transcripts/`, **en `.gitignore`**, retención 30 días, redacción de secretos al escribir (ver §6.3). | 2 |
| 5 Fallback si no carga el skill | **Enrutador determinista** `skills.toml`: tipo de tarea / glob → skill forzado en el ensamblador. El LLM puede además pedir más. | 2 |
| 11 Acciones irreversibles (HITL) | Lista inicial explícita en `policy.toml` (commit, push, borrado, instalar deps, red externa, editar la propia política). | 4 |
| 8 Criterios de aceptación débiles | Linter de specs: rechaza criterios sin comando verificable o sin valor esperado (ver §6.4). | 4 |
| 4 Dreaming | Reglas explícitas de promoción/borrado y aprobación **doble** (EDD automático + humano) (ver §6.5). | 5 |
| 13 Judge | Rúbrica versionada + dataset de calibración humano; el judge no entra al gate hasta superar un acuerdo mínimo configurable. | 5 |
| 12 AI-friendly codebase | Checklist + hook `post-edit` que lo comprueba (ruff, tamaño de función/archivo, tipos). | 4 |
| 3 spec-first → anchored | Regla: la spec se archiva al merge; solo se promueve a `docs/knowledge/` el contrato que sobreviva (ver §6.4). | 4 |
| 7 Cuándo grafos | Criterio de corte en §9. | — |
| 1, 2 Sin medición local | Fase 5 corre una suite propia y reporta números **de este repo**. | 5 |

---

## 3. Estructura del monorepo

```text
context-harness/
├── AGENTS.md                      # [Capa 4] núcleo <150 líneas + índice. CLAUDE.md = `@AGENTS.md`
├── CLAUDE.md
├── README.md                      # presentación del proyecto
├── (docs/knowledge-base.md, docs/reference-implementation.md, docs/plan-implementacion.md)
├── harness.toml                   # presupuestos, umbrales, proveedor, rutas (única config)
├── Makefile                       # make init | test | lint | evals | dev | dream
├── .gitignore                     # transcripts/, working/, .venv, node_modules no existe
│
├── .harness/                      # (A) harness del repo, versionado
│   ├── rules/                     # reglas por glob (carga determinista)
│   │   ├── backend-python.md      # scope: backend/**/*.py
│   │   ├── frontend-alpine.md     # scope: frontend/**
│   │   ├── specs.md               # scope: .harness/specs/**
│   │   └── security.md            # scope: **/*{auth,secret,policy}*
│   ├── skills/                    # carga bajo demanda + skills.toml (enrutador)
│   │   ├── skills.toml            # tipo de tarea/glob → skill forzado
│   │   ├── add-layer-module/SKILL.md
│   │   ├── write-eval-case/SKILL.md
│   │   ├── write-spec/SKILL.md
│   │   └── run-dreaming/SKILL.md
│   ├── specs/
│   │   ├── templates/{light-plan.md, full-spec.md}
│   │   ├── active/                # spec de la tarea en curso
│   │   └── archive/               # al merge
│   ├── memory/                    # 4 capas de Anthropic
│   │   ├── index.md               # [Capa 4] <200 líneas
│   │   ├── wiki/                  # [Capa 3]
│   │   ├── working/               # [Capa 2] progress.md, notes.md, artifacts/
│   │   ├── transcripts/           # [Capa 1] .gitignore
│   │   └── proposals/             # salida de dreaming (versión nueva, sin pisar wiki/)
│   ├── agents/                    # planner, test-writer, implementer, validator, reviewer, explorer, source-auditor
│   ├── hooks/                     # pre_tool.py, post_edit.py, on_stop.py (stdlib, fail-closed)
│   ├── policy.toml                # gates: allow / ask / deny + acciones irreversibles
│   ├── tooling/{mcp.json, sandbox.Dockerfile}
│   └── evals/
│       ├── datasets/              # casos JSONL (bugs históricos, tareas reales)
│       ├── rubrics/               # rúbricas del judge + calibración humana
│       └── reports/               # resultados por corrida (git-ignored salvo baseline.json)
│
├── docs/
│   ├── README.md                  # índice de docs
│   ├── architecture/{layers.md, context-assembly.md, memory.md, policy.md}
│   ├── knowledge/                 # hechos permanentes (indexados por BM25)
│   ├── decisions/                 # ADRs (0001-… ya mapeados desde README §2, §16)
│   └── work/                      # <TICKET>.md — memoria de tarea (se borra al cerrar)
│
├── backend/                       # (B) runtime — Python 3.12, uv
│   ├── pyproject.toml
│   ├── src/harness/
│   │   ├── config.py              # carga y valida harness.toml (pydantic-settings)
│   │   ├── ingest/                # Capa 1: fs, git, env, tickets → Snapshot
│   │   ├── assembler/             # Capa 2: budget, orden por caché, selección de reglas/skills
│   │   ├── memory/                # Capa 3: store por capas, compactación, offload, retrieval BM25
│   │   ├── loop/                  # Capa 4: bucle, providers/, tools/, sandbox, truncado
│   │   ├── verify/                # Capa 5: runners deterministas, judge, schemas, gates de cierre
│   │   ├── observe/               # Capa 6: trazas JSONL, métricas, coste, export OTel opcional
│   │   ├── methods/               # SDD/PDD/ODD: router por tamaño, spec lint, planes
│   │   ├── evals/                 # runner EDD, pass@1, pass^k, regresión, baseline
│   │   ├── dreaming/              # consolidación offline → proposals/
│   │   ├── policy/                # evaluador de gates (compartido con hooks)
│   │   ├── api/                   # FastAPI: routers solo lectura + acciones acotadas
│   │   └── cli.py                 # `harness init|run|assemble|evals|dream|index`
│   └── tests/{unit, contract, golden}/
│
├── frontend/                      # (B) panel — Alpine.js sin build step
│   ├── index.html
│   ├── vendor/alpine.min.js       # vendorizado, versión fijada
│   ├── css/app.css
│   └── js/
│       ├── api.js                 # único módulo que hace fetch
│       ├── store.js               # Alpine.store: sesión activa, filtros
│       └── components/            # un archivo por vista (ver §7)
│
└── scripts/
    ├── init.sh                    # check de sesión [OK]/[WARN]/[FAIL] (exit 1 si FAIL)
    ├── knowledge_index.py         # BM25 stdlib (puede reutilizarse como módulo del backend)
    └── bootstrap-harness.sh       # copia invariantes a otro repo
```

Reglas de la estructura:

- `backend/` y `frontend/` **no se importan entre sí**. Se hablan solo por HTTP (contrato en `docs/architecture/api.md`).
- `backend/src/harness/policy/` es la única implementación de gates; `hooks/*.py` la invocan. Una sola fuente de verdad.
- El frontend se sirve como estático desde FastAPI (`StaticFiles`) en dev/prod. Sin Node, sin bundler.

---

## 4. Las seis capas → módulos

| Capa README | Módulo | Responsabilidad concreta | Salida verificable |
|---|---|---|---|
| 1 Ingesta y estado | `ingest/` | Snapshot inmutable: árbol, git status, env (solo nombres), spec activa, work file. | `Snapshot` (pydantic), serializable. |
| 2 Ensamblador | `assembler/` | Arma el prompt en orden de estabilidad: `[system + tools + AGENTS.md + memory/index.md + catálogo de skills]` → `[rules por ruta + spec activa]` → `[working/progress.md]` → `[turno]`. Aplica presupuesto y registra qué se incluyó/omitió y por qué. | `AssembledContext` con `segments[]` (origen, tokens, razón, cacheable). |
| 3 Memoria y compactación | `memory/` | Store de las 4 capas, retrieval BM25, compactación al umbral, offload de salidas, reinicio de ventana. | Compactación solo en modo conversacional; autónomo = reinicio + disco. |
| 4 Bucle y tooling | `loop/` | pensar → tool → observar; reintentos acotados; sandbox; truncado; sub-agentes con contexto aislado y contrato de retorno. | Cada iteración emite un evento de traza. |
| 5 Verificación | `verify/` | Runners (ruff, pytest, esquemas JSON), gate `on_stop`, judge con rúbrica, HITL. | `GateResult{pass, evidence, kind: det|judge|human}`. |
| 6 Observabilidad | `observe/` | Traza por turno: tokens in/out/caché, latencia, tools, coste, segmentos del ensamblado. | JSONL reproducible; `harness replay <run>`. |

### Orden del ensamblado (invariante, con test golden)

1. Estático/cacheable: system + definiciones de tools + `AGENTS.md` + `memory/index.md` + catálogo (name+description) de skills.
2. Por tarea: reglas cuyo glob coincide con las rutas tocadas + spec activa.
3. Estado: `working/progress.md`.
4. Turno actual.

Un test golden falla si cambia el orden o si algo dinámico se cuela en el bloque 1 (rompería el prompt caching).

### Presupuesto

`harness.toml`:

```toml
[budget]
window_tokens = 200000
effective_ratio = 0.5        # objetivo: no pasar del 50 % de la capacidad efectiva
always_on_max_ratio = 0.15   # núcleo + índice + tools; si pasa → falla `harness audit`
compaction_trigger = 0.65    # solo modo conversacional
agents_md_max_lines = 150
memory_index_max_lines = 200
max_json_tools = 15
```

`harness audit` (también en `init.sh` y CI) mide la capa siempre-inyectada y falla con la lista de qué mover a `skills/` o `rules/`.

---

## 5. Pipeline de trabajo (humano + agentes)

Heredado de implementacion.md, ajustado al README (escalado por tamaño):

```text
init.sh → AGENTS.md → docs/work/<TICKET>.md
  → router de tamaño (methods/router)
      ├─ pequeño : light-plan.md ─────────────┐
      └─ mediano/grande: full-spec.md + HITL ──┤
  → planner (solo lectura) → aprobación humana
  → test-writer (rojo) → implementer (mínimo)
  → validator (suite + criterios de aceptación)
  → reviewer (diff vs plan, contexto limpio)
  → cierre: context gaps, ADR si hubo decisión, resumen al PR, borrar work file
```

- **Carriles:** rápido (docs/typos/config sin lógica: edita → reviewer) y normal (las seis etapas). Ante la duda, normal. El router lo decide por reglas (rutas tocadas, líneas, presencia de lógica), no por el LLM.
- **FAIL → vuelve:** planner→planner, test-writer→test-writer, implementer/validator/reviewer→implementer. Cada reporte lleva `context_gap: agents_md | skill | knowledge`.
- **Commit** solo con orden explícita y tras `PASS` del reviewer (el hook lo frena igual).
- **Reinicio por fase** (Plan / Implement / Verify) o antes si: pregunta repetida, contradicción de un hecho, dos correcciones, >10 archivos leídos sin escribir. Estas señales las calcula `observe/` y las muestra el panel.

---

## 6. Contratos clave

### 6.1 `working/progress.md` (hueco 9)

```markdown
---
task: <TICKET|slug>
phase: plan | implement | verify | done
size: small | medium | large
spec: .harness/specs/active/<file>.md
session: <n>            # contador de reinicios
updated: <ISO-8601>
---
## Objective
## Approved plan        # copiado del planner, con ✓ por paso
## Done
## Remaining            # la sesión nueva continúa desde aquí
## Decisions
## Findings
## Gate reports         # una línea por gate: nombre · PASS/FAIL · evidencia
## Next session         # primera acción concreta
```

Validado por esquema en `init.sh` y en `memory/working.py`. Faltar una sección ⇒ `[FAIL]`. Único escritor: la sesión principal; los sub-agentes solo devuelven reportes.

### 6.2 Truncado (hueco 10)

- Umbral: salida > 80 líneas o > 8 KB ⇒ se escribe completa en `working/artifacts/output_<id>.txt`.
- En contexto: 40 primeras + 20 últimas líneas + `exit_code` + líneas con `error|Traceback|FAIL` + ruta del archivo.
- Parametrizable en `[truncation]` de `harness.toml`; test de propiedad: nunca se pierde el exit code ni un traceback.

### 6.3 Transcripts (hueco 14)

- JSONL por sesión: mensajes, tool calls, resultados, segmentos ensamblados.
- Redacción al escribir: patrones de secretos (tokens, claves, `.env` valores) ⇒ `[REDACTED]`.
- `.gitignore`; retención 30 días (`harness prune`). Nunca se cargan en el turno vivo (test: el ensamblador lanza si recibe una ruta bajo `transcripts/`).

### 6.4 Specs (SDD escalable, huecos 3 y 8)

- `light-plan.md`: objetivo, archivos, test, riesgo. `full-spec.md`: requisitos, contratos, casos borde, criterios GIVEN/WHEN/THEN, **comando de verificación por criterio**.
- **Spec lint** (`methods/spec_lint.py`) rechaza criterio débil: sin comando ejecutable, sin valor esperado, “funciona correctamente”, solo comprueba que el comando existe, o su única evidencia es un judge.
- Ciclo de vida: spec-first. Al merge → `specs/archive/`. Si define un contrato que sigue vigente (API, esquema), se promueve a `docs/knowledge/` y de ahí es spec-anchored; quien cambia el código que lo rompe actualiza el doc (lo verifica el validator).

### 6.5 Dreaming (hueco 4)

- Entrada: 1–100 transcripts + `wiki/` + `index.md`. Salida: `memory/proposals/<fecha>/` (wiki nueva + `changes.md`). **Nunca** escribe en `wiki/`.
- Reglas: fusionar duplicados; una nota se **promueve** si aparece en ≥3 sesiones con evidencia y no la contradice ninguna; se **marca para borrar** si una evidencia posterior la contradice o no se usó en N sesiones; tope duro de notas (`max_wiki_notes`) — “menos es mejor”.
- Aprobación doble: `harness evals --against proposals/<fecha>` sin regresión **y** aprobación humana en el panel. Solo entonces `harness dream --apply` reemplaza.

---

## 7. Frontend (Alpine.js, limpio)

Panel de **inspección y control**, sin lógica de negocio. Una vista por concepto del README:

| Vista | Qué muestra | Endpoint |
|---|---|---|
| Context Inspector | Prompt ensamblado por segmentos, tokens por segmento, barra de presupuesto vs. 15 % / 50 %, bytes cacheables, qué se omitió y por qué. | `GET /runs/{id}/assembly` |
| Memory | Las 4 capas, tamaño de `index.md`, notas del wiki, diff de una propuesta de dreaming con aprobar/rechazar. | `GET /memory/*`, `POST /dream/{id}/approve` |
| Run Timeline | Traza por turno: tools, latencia, tokens, coste; señales de reinicio. | `GET /runs/{id}/trace` |
| Specs & Work | Spec activa, `progress.md`, criterios con estado, resultado del spec lint. | `GET /specs`, `GET /work` |
| Gates & Policy | Reglas allow/ask/deny, decisiones recientes, cola HITL (aprobar/denegar). | `GET /policy`, `POST /hitl/{id}` |
| Evals | Pass@1, pass^k, coste/tarea resuelta, regresión vs. baseline, casos que cambiaron. | `GET /evals/latest` |
| Knowledge | Búsqueda BM25 con `path:line`. | `GET /knowledge/search?q=` |

Convenciones: un componente `x-data` por archivo en `js/components/`, estado compartido solo vía `Alpine.store`, **todo `fetch` pasa por `api.js`**, sin dependencias salvo Alpine vendorizado, tema claro/oscuro con variables CSS, accesible por teclado. Los datos de trazas se muestran **solo lectura**; las únicas escrituras son HITL y aprobar dreaming.

---

## 8. Fases, entregables y criterio de aceptación

Cada fase termina con `make init && make test` en verde. Rigor ODD: el criterio es un comando.

### Fase 0 — Esqueleto y gobierno (cimientos)
- Repo estructurado (§3), `uv` + `pyproject`, `ruff`, `pytest`, `Makefile`, `harness.toml` con esquema validado.
- `AGENTS.md` (<150 líneas, mínimo, índice), `CLAUDE.md`→`@AGENTS.md`, `docs/README.md`, plantillas (work, ADR, specs).
- `scripts/init.sh` (herramientas, archivos base, esquema de progress, env, tests) + `knowledge_index.py` con tests.
- ADR 0001: nombre `.harness/`; 0002: motor propio; 0003: BM25 en memoria; 0004: fail-closed.
- **Aceptación:** `./scripts/init.sh` sale 0; `harness audit` reporta la capa siempre-inyectada y pasa.

### Fase 1 — Núcleo determinista: ingesta + ensamblador + observabilidad
- `ingest/`, `assembler/` (orden, presupuesto, razones de omisión), `observe/` (traza JSONL), contador de tokens enchufable (aproximación por defecto, `count_tokens` de Anthropic opcional).
- CLI `harness assemble --task ... --paths ...` imprime los segmentos.
- **Aceptación:** tests golden de orden y de “nada dinámico en el bloque cacheable”; reglas por glob se activan solo con rutas coincidentes; traza reproducible byte a byte con `FakeProvider`.

### Fase 2 — Memoria y reinicio
- `memory/`: store de 4 capas, validador de `progress.md`, offload de artefactos, retrieval BM25, redacción de secretos, `prune`.
- Enrutador determinista de skills (`skills.toml`) integrado al ensamblador.
- Compactación (solo modo conversacional) con pruebas de que conserva decisiones y estado.
- **Aceptación:** un test simula “matar la sesión” y la siguiente arranca solo desde `AGENTS.md` + `progress.md` y retoma desde *Remaining*; transcripts nunca llegan al ensamblador.

### Fase 3 — Bucle, herramientas y sub-agentes
- `loop/` (≈300 líneas), `providers/{anthropic,fake}`, tools mínimas (read, grep/rg, edit, bash en sandbox), truncado §6.2, sub-agentes con contexto aislado y retorno estructurado, reinicio por subtarea.
- `sandbox.Dockerfile` y ejecución con límites de tiempo/salida.
- **Aceptación:** tarea sintética de punta a punta con `FakeProvider`; test de propiedad del truncado; el `explorer` devuelve ≤ N tokens sin volcar su historial al hilo principal.

### Fase 4 — Verificación, hooks y métodos
- `policy/` + `hooks/{pre_tool,post_edit,on_stop}.py` (fail-closed, stdlib, una sola fuente de verdad), `policy.toml` con lista inicial de irreversibles (HITL).
- `verify/`: runners deterministas, gate de cierre; `methods/`: router de tamaño, `spec_lint`, plantillas SDD/PDD.
- Checklist AI-friendly + `post_edit` que la vigila.
- **Aceptación:** tests de gates (payload ilegible ⇒ deny; editar la política ⇒ ask); `on_stop` bloquea con un test rojo; `spec_lint` rechaza criterios débiles de un set de ejemplos malos.

### Fase 5 — EDD, judge y dreaming
- `evals/`: runner, datasets iniciales (≥ 20 casos reales/sintéticos de este repo), pass@1, pass^k, coste por tarea, regresión vs. `baseline.json`.
- `verify/judge` con rúbrica + dataset de calibración humana; umbral de acuerdo para habilitarlo.
- `dreaming/`: propuestas sin pisar `wiki/`; flujo de aprobación doble.
- **Aceptación:** un cambio de prompt que baje la suite **falla CI**; dreaming genera una propuesta, la compara contra el baseline y no modifica `wiki/` sin `--apply`. Primer informe con **números propios** (cierra huecos 1 y 2).

### Fase 6 — API y panel Alpine.js
- FastAPI (routers de §7, solo lectura + HITL + aprobar dreaming), servido junto al estático. Vistas de §7.
- **Aceptación:** contrato de la API testeado; el Context Inspector muestra, para una corrida real, los mismos tokens por segmento que la traza; cero llamadas `fetch` fuera de `api.js` (test/lint con `grep`).

### Fase 7 — Endurecimiento y portabilidad
- `bootstrap-harness.sh` (copiar invariantes a otro repo: agentes, hooks, init, buscador) + guía `docs/adopt.md` con el modelo de capas (reglas / skills / knowledge) y la advertencia del workspace padre.
- CI: `init`, `lint`, `test`, `audit`, `evals`. README de arranque y ADRs al día.
- **Aceptación:** adoptar el harness en un repo vacío de prueba y que `init.sh` pase.

---

## 9. Criterio para escalar a un grafo (hueco 7)

Mantener Markdown + hooks + bucle propio **hasta** que ocurra alguno de estos, medido en las trazas:
1. Un flujo necesita **recuperación tras caída** de proceso a mitad de camino (no basta reinicio desde `progress.md`).
2. Más de ~5 ramas condicionales con **reglas de negocio** que hoy viven en prosa y fallan en evals.
3. Aprobaciones humanas **asíncronas de horas/días** sobre un mismo flujo.

Si se cumple, se envuelve solo ese flujo en LangGraph/Temporal; el resto no cambia.

---

## 10. Métricas del propio harness (EDD)

Medidas por `harness evals` y mostradas en el panel; se comparan siempre contra `baseline.json`:

| Métrica | Falla CI si… |
|---|---|
| Tasa de resolución (pass@1) y pass^k sobre el dataset | baja más de X pts (configurable) |
| Coste por tarea resuelta | sube más de Y % |
| Capa siempre-inyectada | > `always_on_max_ratio` |
| Tasa de regresión interna | algún caso histórico que pasaba deja de pasar |
| Acuerdo judge–humano | < umbral y el judge está en el gate |

---

## 11. Qué NO se hace (por el propio README)

- No se copian reglas ajenas: `AGENTS.md` nace casi vacío y crece solo por *context gap* real.
- No SDD completo para cambios chicos; no spec-as-source.
- No memoria vectorial/grafo para estado operativo; no RAG por embeddings.
- No más de 15 tools JSON expuestas a la vez; lo demás, CLI o skills.
- Lo que el modelo siga incumpliendo en Markdown **se convierte en hook**, no se reescribe el texto.

## 12. Orden de arranque sugerido

Fase 0 → 1 → 2 son la base verificable sin gastar un token de LLM (todo con `FakeProvider`). Empezar el panel (Fase 6) solo cuando la traza de la Fase 1 ya tenga formato estable.

---

## 13. Estado de implementación

Fases 0–7 implementadas (ver [README](../README.md)). Desviaciones respecto al plan:
- Resueltas en ADRs 0001–0006 (nombre, motor, BM25, fail-closed, ciclo de spec, dreaming).
- `source-auditor` no se incluyó (era específico del backend ETL de la referencia).
- Los evals usan `FakeProvider`; el benchmark con modelo real queda fuera (ver «Estado y límites» del README).
- Judge: implementado y calibrable, pero sin dataset de calibración propio todavía.
