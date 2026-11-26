# Context Harness

Un **context harness** completo y medible: el runtime que decide qué información entra a la ventana de un modelo, qué puede ejecutar, cómo persiste su estado y cómo se verifica lo que produce — más el panel para inspeccionarlo y el harness que gobierna el propio repo.

> El modelo es el motor. El harness es el chasis, los frenos y el tablero. `agente = modelo + harness`.

Monorepo simple: **backend Python** (FastAPI, un módulo por capa) + **frontend Alpine.js** sin build step. Todo gira en torno al harness.

## Qué incluye

| | |
|---|---|
| **Seis capas** | ingesta · ensamblador de contexto · memoria/compactación · bucle y tools · verificación · observabilidad |
| **Memoria de 4 capas** | inyectado → wiki → working → transcripts (nunca en vivo), con *dreaming* offline y doble aprobación |
| **Gates deterministas** | política allow/ask/deny, hooks fail-closed, cola HITL |
| **Metodologías** | SDD escalable (light-plan / full-spec), *spec lint*, enrutado por tamaño, EDD |
| **Evals** | 47 casos propios; pass@1, pass^k, coste por tarea resuelta, regresión contra `baseline.json` |
| **Panel** | Context Inspector, Memoria, Run Timeline, Specs & Work, Gates & Policy, Evals, Knowledge |

Las cifras y umbrales conceptuales (40–50 %, 15–20 %, 60–70 %…) son heurísticas de la [base de conocimiento](docs/knowledge-base.md); aquí son **configuración medible** (`harness.toml`) y se verifican con `make audit` y `make evals`.

## Inicio rápido

Requisitos: Python ≥ 3.12 y [`uv`](https://docs.astral.sh/uv/).

```bash
make setup      # instala dependencias (backend/.venv)
make init       # check de sesión: [OK]/[WARN]/[FAIL]
make test       # 110 tests
make audit      # ¿cabe la capa siempre-inyectada en su presupuesto?
make evals      # suite EDD contra el baseline
make dev        # API + panel en http://127.0.0.1:8000
```

CLI (`uv run --project backend harness <cmd>`):

| Comando | Qué hace |
|---|---|
| `assemble --task T --paths a b` | Muestra el contexto ensamblado por segmentos |
| `audit` | Mide la capa siempre-inyectada |
| `index "consulta"` | Búsqueda BM25 sobre `docs/knowledge` (`path:line`) |
| `run "tarea"` | Corre el bucle (`[provider] name` en `harness.toml`: `fake` \| `anthropic`) |
| `evals [--update-baseline]` | Suite EDD; sale ≠ 0 si hay regresión |
| `dream` · `dream --approve ID` · `dream --apply ID` | Consolidación offline de memoria |
| `check-progress` · `prune` · `stop-gate` · `serve` | Utilidades |

Para usar el proveedor real: `uv sync --project backend --extra anthropic`, `ANTHROPIC_API_KEY` en el entorno y `name = "anthropic"` en `harness.toml`.

## Estructura

```text
.
├── AGENTS.md                # núcleo siempre inyectado (<150 líneas) + índice   · CLAUDE.md → @AGENTS.md
├── harness.toml             # única configuración: presupuestos, truncado, evals
├── .harness/                # DATOS del harness del repo (Markdown/TOML), versionados
│   ├── rules/               # reglas por glob (carga determinista)
│   ├── skills/              # divulgación progresiva + skills.toml (fallback determinista)
│   ├── specs/               # templates/ · active/ · archive/
│   ├── memory/              # index.md · wiki/ · working/ · transcripts/ · proposals/
│   ├── agents/              # planner, test-writer, implementer, validator, reviewer, explorer
│   ├── hooks/               # pre_tool.py · post_edit.py · on_stop.py (stdlib, fail-closed)
│   ├── policy.toml          # gates allow/ask/deny + acciones irreversibles
│   ├── tooling/             # mcp.json · sandbox.Dockerfile
│   └── evals/               # datasets/ · rubrics/ · reports/ (baseline.json)
├── backend/                 # CÓDIGO del runtime (Python 3.12, uv)
│   └── src/harness/         # ingest · assembler · memory · loop · verify · observe
│                            # methods · evals · dreaming · policy · api · cli
├── frontend/                # panel Alpine.js (sin build). Solo habla HTTP vía js/api.js
├── docs/                    # base de conocimiento, arquitectura, ADRs, knowledge, work
└── scripts/                 # init.sh · knowledge_index.py · bootstrap-harness.sh
```

**`.harness/` son datos; `backend/src/harness/` es el código que los lee y escribe.** Sin el backend, `.harness/` ya gobierna a Claude Code o Cursor mediante reglas, skills, specs y hooks; el backend añade medición, el bucle propio y el panel.

## Cómo funciona

Cada turno pasa por el mismo ciclo. Lo **determinista** (software) rodea al núcleo **probabilístico** (modelo): el modelo nunca decide qué se inyecta, qué se permite ni cuándo se cierra.

```mermaid
flowchart TD
    subgraph IN["1 · Ingesta y estado"]
        W["Mundo: filesystem, git, env (solo nombres), spec activa, progress.md"]
    end

    subgraph ASM["2 · Ensamblador (determinista)"]
        direction TB
        B1["Bloque 1 estático y cacheable<br/>system + tools + AGENTS.md + memory/index.md + catálogo de skills"]
        B2["Bloque 2 por tarea<br/>reglas por glob + skills forzadas + spec activa"]
        B3["Bloque 3 estado: progress.md"]
        B4["Bloque 4: turno actual"]
        B1 --> B2 --> B3 --> B4
    end

    subgraph LOOP["4 · Bucle de ejecución"]
        M(["Modelo<br/>probabilístico"])
        G{"Gate de política<br/>deny · ask · allow"}
        T["Herramienta<br/>read · grep · edit · bash"]
        TR["Truncado<br/>40 + 20 líneas, exit code y errores siempre;<br/>el resto a artifacts/"]
        M -->|"llamada a tool"| G
        G -->|allow| T
        G -->|"ask"| H["Cola HITL<br/>aprobación humana"]
        G -->|deny| X["Bloqueado:<br/>el modelo recibe el motivo"]
        H -->|aprobada| T
        T --> TR -->|"observación"| M
        X --> M
    end

    subgraph VER["5 · Verificación"]
        V["Gate de cierre on_stop:<br/>lint + tests + criterios de aceptación"]
        R["reviewer: diff vs plan<br/>contexto limpio"]
    end

    subgraph MEM["3 · Memoria"]
        P["working/progress.md<br/>Done · Remaining · Next session"]
        TS[("transcripts/<br/>capa 1, nunca en vivo")]
    end

    subgraph OFF["Ciclo offline"]
        D["dreaming: propone wiki nueva"]
        E["evals EDD vs baseline"]
        HA["aprobación humana"]
        WK[("wiki/ capa 3")]
        D --> E --> HA --> WK
    end

    OBS["6 · Observabilidad<br/>traza JSONL: tokens, caché, coste, gates"]

    W --> ASM
    ASM -->|"system + contexto"| M
    M -->|"sin más tools"| V
    V -->|FAIL| M
    V -->|PASS| R
    R -->|FAIL| M
    R -->|PASS| P
    P -->|"reinicio: ventana limpia por subtarea"| ASM
    LOOP -.-> OBS
    LOOP -.->|"redactado"| TS
    TS --> D
    WK -.->|"índice en el bloque 1"| ASM
```

Lectura rápida: **(1)** se captura el estado, **(2)** el ensamblador arma el prompt en orden de estabilidad para maximizar caché, **(4)** el modelo propone herramientas y cada una pasa por la política antes de ejecutarse, **(5)** nada se da por terminado sin verificación determinista, **(3)** el avance se guarda en disco y la siguiente subtarea arranca con ventana limpia. Aparte, *dreaming* aprende de los transcripts sin tocar la memoria viva hasta que los evals y un humano lo aprueban.

## Cómo se trabaja

```text
init.sh → AGENTS.md → docs/work/<TICKET>.md
  → router de tamaño:  pequeño → light-plan  ·  mediano/grande → full-spec + aprobación humana
  → planner (solo lectura) → humano aprueba
  → test-writer (rojo) → implementer (mínimo) → validator → reviewer (diff vs plan)
  → cierre: context gaps, ADR si hubo decisión, resumen al PR, borrar el work file
```

Lo que el modelo no puede saltarse vive en **hooks**, no en prosa. Si una instrucción en Markdown se repite porque el modelo la incumple, se borra del texto y se convierte en hook.

## Principios

1. **Empezar vacío, crecer por evidencia.** Una línea entra en `AGENTS.md` solo ante un error recurrente real.
2. **Determinista primero.** Inyección, reglas por glob, gates, truncado y cierre son software; el modelo hace lo que el software no puede.
3. **Menos memoria, mejor.** Pocas notas de alto valor rinden más que cientos obsoletas; dreaming propone, evals y humano deciden.
4. **Nada entra sin medirse.** `make evals` falla si baja pass@1, regresa un caso o sube el coste por tarea.
5. **Fail-closed.** Ante cualquier duda, el gate bloquea.

## Documentación

| | |
|---|---|
| [docs/knowledge-base.md](docs/knowledge-base.md) | Base conceptual (fuentes: Anthropic *Components of Agent Memory*, Böckeler sobre SDD y context engineering) |
| [docs/reference-implementation.md](docs/reference-implementation.md) | Referencia: el harness aplicado a un backend ETL |
| [docs/plan-implementacion.md](docs/plan-implementacion.md) | Plan, fases y criterios de aceptación |
| [docs/architecture/](docs/architecture/) | Capas, ensamblado, memoria, política, API |
| [docs/decisions/](docs/decisions/) | ADRs (0001–0006): nombre, motor, BM25, fail-closed, ciclo de spec, dreaming |
| [docs/adopt.md](docs/adopt.md) | Llevar el harness a otro repo |

## Estado y límites

- Los evals corren con un proveedor **determinista** (`FakeProvider`): miden el harness, no la calidad de un modelo real. Un benchmark con modelo real (SWE-bench, τ-bench) no se ha corrido aquí.
- El *judge* existe con calibración humana, pero no hay dataset de calibración propio todavía (no puede bloquear hasta superar `[judge] min_agreement`).
- El sandbox (`.harness/tooling/sandbox.Dockerfile`) se entrega pero el bucle ejecuta con timeout local por defecto.
- Los hooks no ven ediciones hechas desde dentro de un proceso Python (límite documentado en [policy.md](docs/architecture/policy.md)).
