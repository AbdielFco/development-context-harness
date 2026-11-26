# Harness implementado — why-harness y el backend CONEP

Qué se construyó, cómo corre, y en qué se apartó la adopción del backend respecto de la plantilla. Hechos tomados de `why-harness/` y `data-extraction-conep-back-end/`. El mapa conceptual general (SDD, combo, memoria de Anthropic) está en [knowledge-base.md](knowledge-base.md).

## Qué es cada carpeta

| Carpeta | Rol |
|---|---|
| `why-harness/` | Plantilla genérica. El porqué de cada pieza. Código propio: dos scripts de stdlib (`scripts/init.sh`, `scripts/knowledge_index.py`) y sus tests. Sin dominio. |
| `data-extraction-conep-back-end/` | El mismo harness instalado sobre el ETL. Las capas de proyecto están llenas (indicadores, fuentes, skills de scraping, gates de Cloud Run y del Sheet). |

La frase del template: el modelo es el motor; el harness es el chasis, los frenos y el tablero. Fórmula: `agente = modelo + harness`. El harness no hace más inteligente al modelo. Reduce formas de fallar. Las reglas en Markdown son sugerencias. Obligatorios de verdad son el hook y `init.sh`.

Fallos que ataca, y la pieza que los cubre:

| Fallo | Pieza |
|---|---|
| Lee de más | Búsqueda `path:line` y skills a demanda |
| Olvida | Work file, decisiones, knowledge en disco |
| Edita antes de entender | `planner` de solo lectura + aprobación humana del plan |
| Se autoaprueba | `test-writer` separado del `implementer`; `reviewer` con contexto limpio |
| Cruza límites | `gates.py` en cada comando de shell |
| Repite el mismo hueco | Context gap al cerrar la tarea |

Tres niveles, del template: prompt engineering es un mensaje; context engineering es qué entra en una sesión; harness engineering es la estructura que hace que cualquier sesión salga bien.

## Dos clases de archivo

**Invariantes** (en la plantilla se copian y no se reescriben para meter reglas del proyecto): los cinco agentes, el hook, `init.sh`, el buscador.

**Capas del proyecto** (lo único que cambia entre repos):

| Capa | Pregunta | Dónde |
|---|---|---|
| Reglas y comandos | Qué está permitido y cómo se corre | `AGENTS.md` |
| Cómo se escribe código aquí | Qué patrón seguir | skills |
| Qué es verdad en el dominio | Qué significa un dato y de dónde sale | `docs/knowledge/` |

Un context gap nombra la capa. Nunca se "arregla" editando el prompt de un agente para meter una regla del proyecto: eso acopla el agente al dominio.

El skill de instalación es `why-harness/.cursor/skills/adopt-harness/SKILL.md`. La guía humana es `why-harness/docs/adopt.md`. Copia los invariantes, llena los bloques `PROJECT` de `AGENTS.md`, la tupla `GATES` y el bloque `PROJECT CONFIG` de `init.sh`, crea una skill del área que más se toca, y siembra tres o cuatro entidades. El resto llega por context gaps. Aviso explícito del adopt: Cursor carga el `hooks.json` del workspace abierto. Si el workspace es una carpeta padre, el hook del repo hijo no es el que corre.

## Pipeline

Orden fijo. El agente no decide sobre la marcha si hace falta test o revisión.

```text
init.sh
  → AGENTS.md
  → docs/work/<TICKET>.md
  → planner (solo lectura)
  → aprobación humana del plan
  → test-writer (test que falla)
  → implementer (cambio mínimo)
  → validator (suite y aceptación)
  → reviewer (solo lectura, diff contra el plan)
  → cierre: context gaps, decisión si la hubo, resumen al PR, borrar el work file
```

Commit solo con orden explícita, y solo después de que el reviewer devuelva `PASS`. No hay agente de commit.

Cada agente devuelve `PASS` o `FAIL` con: qué está mal, qué está incompleto, sugerencias, y el context gap (`AGENTS.md`, una skill, o `docs/knowledge/`).

| FAIL de | Vuelve a |
|---|---|
| planner | planner |
| test-writer | test-writer |
| implementer | implementer |
| validator | implementer |
| reviewer | implementer |

### Carriles (plantilla)

| Carril | Cuándo | Etapas |
|---|---|---|
| Rápido | Docs, typos, comentarios, config sin lógica | orquestador edita → reviewer |
| Normal | Cualquier lógica, comportamiento o interfaz | las seis etapas |

Ante la duda, carril normal. El reviewer corre en los dos porque es la revisión barata que atrapa secretos y restos de debug.

En el backend, `AGENTS.md` no define carriles. El pipeline que escribe es siempre el normal, más un agente opcional fuera de la cadena.

### Agentes del backend

Viven en `data-extraction-conep-back-end/.ai/agents/`. `uv run pyaisync generate` escribe las copias de `.cursor/agents/` y `.claude/agents/`. Se edita `.ai/`. Una copia generada editada a mano es conflicto: `pyaisync check` sale 2 e `init.sh` falla.

| Agente | Qué hace | Escribe |
|---|---|---|
| planner | Localiza el indicador (`id:` / `route:` o el índice), lee doc, fuente y `code:`, devuelve plan (archivos, test, reuso, gates, riesgos). | No |
| test-writer | Deja el test rojo definido en el plan. | Sí, el test |
| implementer | Pone el test en verde con el cambio mínimo. | Sí, el código |
| validator | Corre el índice de knowledge, `uv run pytest`, y compara el valor extraído con la fuente. No escribe el Sheet. | No (pytest puede escribir `reportes/` y `.coverage`; el agente lo trata como salida, no como edición) |
| reviewer | Diff contra el plan aprobado, contexto limpio. | No |
| source-auditor | Opcional. A pedido, antes de un release, o cuando una fuente empieza a fallar. Compara `method`, `protection` y técnicas de evasión entre `extract.py`, `docs/knowledge/` y las skills de scraping. | No |

Herramientas del planner y del auditor: read, grep, glob, web. Sin edición.

## Memoria

La conversación no es memoria. Tres tipos, un escritor del work file (la sesión principal). Los subagentes devuelven reportes y no tocan ese archivo.

| Tipo | Pregunta | Dónde | Dura |
|---|---|---|---|
| Tarea | Dónde quedamos | `docs/work/<TICKET>.md` | Hasta cerrar la tarea |
| Decisión | Por qué es así | `docs/decisions/NNNN-*.md` | Permanente |
| Hecho | Qué es verdad | `docs/knowledge/` | Permanente, se actualiza |

`<TICKET>` en CONEP es el id de rama, por ejemplo `APP_FACTORY-1412`. Sin ticket, un slug kebab-case. Plantilla: `docs/work/0000-template.md` (Phase, Objective, Approved plan, Done, Remaining, Decisions, Findings, Gate reports, Verification, Next session).

Cambio de sesión al cerrar cada fase (Plan, Implement, Verify), o antes si la sesión repite una pregunta ya escrita en el work file, contradice un hecho, recibe dos correcciones, o lee más de 10 archivos sin escribir. La sesión nueva lee `AGENTS.md`, el work file, y en CONEP como máximo el doc del indicador. Sigue desde "Remaining". Antes de cerrar la fase, `./scripts/init.sh` tiene que pasar.

Al cerrar: aplicar context gaps, añadir un decision file si el código no muestra el porqué, resumen en el PR, borrar `docs/work/<TICKET>.md`.

El template dice que no hace falta carpeta de investigaciones: un hallazgo que vale se vuelve hecho o decisión. El backend igual creó `docs/investigations/`. Hoy solo está `0000-template.md`. `docs/decisions/` tiene la plantilla y `0001-employment-endpoints.md`.

### Context gap

Cada reporte nombra la capa que faltó. Al cerrar, el orquestador la aplica:

| El agente no sabía | Capa |
|---|---|
| Qué comando corre, qué pide permiso | `AGENTS.md` |
| Cómo se estructura o se prueba este tipo de código | skill |
| Qué significa un dato, de dónde sale | `docs/knowledge/` |

Eso es el aprendizaje del harness: el hueco se paga una vez, en disco, no en la conversación.

## Qué entra al contexto

| Siempre | A demanda | Aislado | Cero tokens |
|---|---|---|---|
| `AGENTS.md` corto | Cuerpo de la skill si el trigger coincide | Subagentes: devuelven solo el reporte | Hook |
| `description` de cada skill | Chunk `path:line` de knowledge | | `init.sh` |
| | Work file de la tarea activa | | |

`AGENTS.md` enlaza. No copia la arquitectura. Una línea siempre cargada tiene que evitar más tokens de los que cuesta.

En Claude Code, `.ai/rules/agents-entry.md` importa `@AGENTS.md` hacia `CLAUDE.md` (`always: true`, target `claude`). Cursor carga `AGENTS.md` nativo. Por eso `.ai/config.toml` deja `targets = ["cursor", "claude"]` y no habilita opencode: ese target generaría `AGENTS.md` desde `.ai/rules/` y chocaría con el archivo escrito a mano. `tests/unit/test_harness.py` falla si aparece otro target.

## Knowledge: BM25 en memoria

`scripts/knowledge_index.py` en los dos repos. Decisión de la plantilla: ADR `why-harness/docs/decisions/0004-in-memory-bm25-over-embeddings.md` (2026-11-19).

- Índice BM25 (`k1 = 1.5`, `b = 0.75`) sobre `docs/knowledge/**/*.md`.
- Se construye en cada llamada. Nada se escribe a disco. No hay índice commiteado que se desfase.
- Stdlib. Determinista. No entiende sinónimos.
- Alternativas rechazadas: embeddings (dependencia, índice que deriva, resultado no determinista) y `grep` solo (sin ranking).
- Revisitar si el corpus pasa de miles de documentos o las consultas dejan de usar las palabras de los docs.

Uso:

```bash
# plantilla
python3 -m scripts.knowledge_index search "<query>"

# backend
uv run python -m scripts.knowledge_index search "<query>"
```

Con `id:`, `route:` o nombre de pestaña, el backend dice buscar el texto directo bajo `docs/knowledge/` en lugar del ranking.

### Cómo está sembrada en CONEP

`docs/knowledge/README.md`: fuente publica el dato, indicador lo define y dice cómo lo toma el ETL, sector agrupa.

```text
docs/knowledge/
├── sources/<sigla>.md
├── indicators/<sector>/<slug>.md
└── sectors/<sector>.md
```

Doce sectores con documento. Cada indicador del catálogo tiene archivo. El contenido de knowledge es español; los nombres de archivo y `AGENTS.md` son inglés. El filename es un slug y puede diferir del `id` de Firestore.

El validator exige que la primera coincidencia del índice para el `sheet_tab` (o el título, si `sheet_tab` es `none`) sea el doc de ese indicador, y que `uv run pytest` salga verde, incluido `test_knowledge_catalog.py`.

## init.sh

Check de sesión. Una línea por chequeo: `[OK]`, `[WARN]`, `[FAIL]`. Cualquier `[FAIL]` sale 1 y la sesión no avanza. Se corre al empezar y antes de cerrar una fase.

La plantilla deja un bloque `PROJECT CONFIG` (`TOOLS`, `TEST_CMD`, `PROJECT_FILES`) para que el adoptador lo llene. El backend reemplazó ese esqueleto por un script propio, `data-extraction-conep-back-end/scripts/init.sh`, con cinco secciones:

1. **Tooling.** `uv` instalado. `uv sync --check` (no sincroniza: un `.venv` viejo se detiene aquí). Si no coincide, el mensaje es correr `uv sync`, y el gate de shell pide confirmación.
2. **Archivos base.** Existen `AGENTS.md`, `.cursorignore`, `.ai/config.toml`, `.ai/hooks.toml`, `gates.py`, la skill `conep-endpoint`, los seis agentes, `docs/README.md`, y las plantillas de work, decisions e investigations.
3. **Archivos generados.** `uv run --no-sync pyaisync check`. Exit 0: coinciden con `.ai/`. Exit 1: drift, hay que `pyaisync generate`. Exit 2 con `CONFLICT`: alguien editó una copia generada. `Failed to spawn`: falta `pyaisync` en el venv.
4. **Env.** No lee `.env` ni `.env.example`. Solo existencia. Falta `.env.example` → `[FAIL]`. Falta `.env` → `[WARN]`.
5. **Tests.** `uv run --no-sync pytest tests/unit -q`. Rojo → `[FAIL]`.

Los tests del harness en el backend están en `tests/unit/test_harness.py` (targets de pyaisync y ramas de `init.sh`) y `tests/unit/test_gates.py`.

## Hooks: lo que el modelo no puede saltarse

Cursor `beforeShellExecution` recibe el comando por stdin y responde `allow`, `ask` o `deny`. `failClosed: true` bloquea si el script falla o no arranca. Claude Code no tiene fail-closed: el comando termina en `|| exit 2` para que un intérprete ausente también bloquee. `gates.py` es stdlib y se invoca con `python3`, no con `uv run`, para que funcione con el venv roto.

### Plantilla

`why-harness/.cursor/hooks.json` → `python3 .cursor/hooks/gates.py`. Solo shell. Un payload ilegible se niega (ADR 0003, fail closed). La tupla `GATES` es el único bloque editable. Cubre commit, push, reset hard, clean, rm, borrados, gestores de paquetes (uv, pip, poetry, npm, cargo), deploy, terraform, kubectl, y cualquier comando que nombre `.cursor/hooks`.

No ve una edición de archivo, una escritura dentro de un proceso, ni un delete hecho en Python.

### Backend

Fuente: `.ai/hooks/gates.py` y `.ai/hooks.toml`. pyaisync materializa `.cursor/hooks.json`. El JSON del backend registra dos eventos, los dos con `python3 .ai/hooks/gates.py || exit 2` y `failClosed: true`:

- `beforeShellExecution`
- `preToolUse` (sin matcher, porque pyaisync 0.1.0 en Cursor solo matchea Write y se perderían StrReplace y Delete)

El script distingue el caller por `hook_event_name`. Cursor shell usa `{permission, user_message, agent_message}`. Claude `PreToolUse` usa `hookSpecificOutput.permissionDecision`. Un payload que no es JSON, un comando que no es string, o una excepción, se niegan con exit 2 y las dos formas de respuesta a la vez.

Gates de shell que piden confirmación (`ask`):

| Patrón | Motivo |
|---|---|
| `git` … `commit` / `push` (hasta 400 caracteres entre medio, incluye saltos de línea) | commit, push |
| `git rm`, `rm `, `-delete` | borrar |
| `gcloud iam`, `gcloud secrets`, `gcloud firestore` | IAM, Secret Manager, Firestore |
| `gcloud` … `run` … `deploy` | un deploy local se salta el tag en main |
| `uv add` / `uv remove` / `uv pip install` | dependencias |
| `uv sync` excepto `uv sync --check` | sincronizar el venv |
| un comando `firebase` | Firestore o Firebase |
| `run.app` | llamada al servicio de qa o prod |
| `curl` con `update-` | escritura al Google Sheet |
| el comando nombra `gates.py`, `hooks.toml`, `.claude/settings.json` o `.cursor/hooks.json` | editar el propio gate |

Gates de edición: `Write`, `StrReplace`, `Edit`, `Delete`, `EditNotebook` sobre esos cuatro archivos también piden confirmación. Cualquier otro path de edición se permite. Un `preToolUse` de Cursor que no es edición responde `{}` y deja los chequeos propios de esa herramienta.

Lo que el hook sigue sin ver, y `AGENTS.md` deja en el sí humano: editar `api/middleware.py` o `core/config.py`, escribir el Sheet desde el proceso Python, un `shutil.rmtree`.

### Hook de la raíz del workspace

`CONEP ETL/.cursor/hooks.json` apunta a `python3 data-extraction-conep-back-end/.cursor/hooks/gates.py`. Ese path no existe. El script real es `data-extraction-conep-back-end/.ai/hooks/gates.py`, y el `hooks.json` de adentro del backend sí lo apunta bien. Con el workspace abierto en la carpeta padre, el hook que corre es el de la raíz, falla al no encontrar el archivo, y `failClosed` corta todo el shell. Es el caso que `docs/adopt.md` advierte.

## Skills y reglas del backend

Skills en `.ai/skills/`. pyaisync las copia a `.claude/skills/`. La `description` del frontmatter es el trigger: siempre cargada; el cuerpo entra si la tarea coincide.

| Área | Skills |
|---|---|
| Contrato de un endpoint nuevo | `conep-endpoint` |
| Cómo se lee una fuente | `conep-scraping`, `conep-scraping-ethics`, `conep-http-scraping`, `conep-dom-scraping`, `conep-network-scraping`, `conep-browser-automation`, `conep-chart-scraping`, `conep-api-reverse`, `conep-api-replay`, `conep-ai-automation`, `conep-extraction-resilience` |

Varias skills traen scripts o ejemplos (`probe_source.py`, `har_summary.py`, `embed_provider.py`) para no describir el procedimiento solo en prosa.

Regla determinista aparte del hook: `.ai/rules/etl-extract-policy.md` (generada como `.cursor/rules/etl-extract-policy.mdc`). El source-auditor la usa como checklist de `extract.py`. El mapa de técnicas está en `docs/architecture/scraping.md`.

Reglas de código que `AGENTS.md` mantiene siempre visibles, porque un fallo aquí es caro:

- Layout `etl/pipelines/<sector>/<indicator>/{extract,transform,load,pipeline}.py`. HTTP en `api/blueprints/`. Helpers en `etl/{extract,transform,load}`.
- Auth fail-closed. `get_environment()` sin default. Nunca `ENV=local` en Cloud Run. En qa/prod todo request lleva `Authorization: Bearer`, salvo `OPTIONS`.
- Sin `print`, sin `except` desnudo, payload en `BytesIO`, excepciones de `etl.exceptions`, logger `logging.getLogger(__name__)`.
- No leer `.env` ni un JSON de service account. Los nombres están en `.env.example`.
- `api/run_tracking.py` convierte `error: True` con HTTP 200 en 503 para que Cloud Tasks reintente. `pipeline.run` no devuelve 500.
- Un 401 en un job programado es casi siempre `OIDC_AUDIENCE` o `OIDC_ALLOWED_SUBJECTS`.
- `TASKS_LOCATION` o `TASKS_QUEUE` vacíos hacen que el dispatcher responda 500. El resto de la API arranca.
- `USE_EMULATORS=true` es solo local.

Estado de negocio, distinto de la memoria del agente (`docs/architecture/state.md`): el Google Sheet (`BOOK_ID`) guarda valores de indicadores. Firestore guarda estado de corrida, `dispatch/{fecha}` y `validation_reports/latest`.

## Cómo se recorre una tarea en el backend

1. `./scripts/init.sh`. Un `[FAIL]` detiene la sesión. Si el aviso es `.venv does not match uv.lock`, `uv sync` (el gate pregunta) y se vuelve a correr init.
2. Leer o crear `docs/work/<TICKET>.md`.
3. Índice de docs: `docs/README.md`. Layout de indicadores: `docs/architecture/indicators.md`.
4. **planner.** Busca el indicador. Devuelve el plan. La sesión principal lo copia al work file.
5. **Humano** aprueba el plan. Es el punto barato: todavía no hay código.
6. **test-writer** deja el test rojo.
7. **implementer** lo pone verde, reusando lo que el plan marcó.
8. **validator** corre índice + `uv run pytest` + comparación con la fuente publicada. No escribe el Sheet.
9. **reviewer** mira el diff contra el plan.
10. Cierre: knowledge actualizada, decision file si hizo falta, resumen en el PR, borrar el work file. Commit y push solo con sí, y el hook los frena igual hasta esa confirmación.

`source-auditor` no entra en esa cadena. Se llama cuando una fuente falla, antes de un release, o a pedido.

## Dónde la adopción se apartó de la plantilla

| Plantilla (`why-harness`) | Backend CONEP |
|---|---|
| Agentes, hook y skills bajo `.cursor/` | Fuente en `.ai/`. `.cursor/` y `.claude/` son generados por pyaisync. |
| Cinco agentes, no se editan al adoptar | Los cinco están reescritos para indicadores CONEP, más `source-auditor`. |
| `gates.py` solo shell, genérico | Shell y ediciones de los archivos del propio hook. Gates de gcloud, firebase, Sheet, `run.app`, `uv sync`. |
| `init.sh` con bloque `PROJECT CONFIG` | Script propio: uv, pyaisync, `.env`, `pytest tests/unit`. |
| Carril rápido y carril normal | Sin carriles en `AGENTS.md`. Siempre el pipeline completo. |
| Knowledge de ejemplo (customer, order) | Catálogo real: 12 sectores, fuentes, un archivo por indicador. |
| Sin carpeta de investigaciones | `docs/investigations/` existe; solo la plantilla. |
| Decisiones como memoria permanente usada | Casi vacía: plantilla + un ADR de endpoints de empleo. |
| `AGENTS.md` con bloques `PROJECT` marcados | `AGENTS.md` a mano, sin marcadores. Por eso opencode está apagado. |
| Hook en `.cursor/hooks/gates.py` | Hook en `.ai/hooks/gates.py`. La raíz del workspace todavía apunta al path viejo, que no existe. |
| Tests unittest de stdlib | pytest en `tests/unit/test_gates.py` y `test_harness.py`, y el catálogo de knowledge entra en la suite del validator. |

## Qué queda determinista y qué no

| El software lo garantiza | Sigue dependiendo del modelo o del humano |
|---|---|
| `init.sh` no deja avanzar con `[FAIL]` | Elegir el agente correcto y no saltarse etapas |
| El hook pide sí antes de commit, push, deploy, borrado, `uv sync`, curl al Sheet | No editar `api/middleware.py` o `core/config.py` sin sí (el hook no lo ve) |
| Editar los archivos del hook pide sí | No escribir el Sheet desde Python |
| pyaisync detecta drift de `.cursor/` y `.claude/` | Cargar el cuerpo de una skill |
| El índice BM25 es el mismo en cada llamada | Clasificar un context gap en la capa correcta |
| | Cambiar de sesión cuando el contexto ya se contaminó: el harness solo da las señales |
