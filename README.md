# Context Harness — base de conocimiento

Documento de trabajo. Consolida la conversación sobre qué es un context harness, qué usan los equipos, qué se ha mostrado más eficiente, dónde entran SDD / PDD / ODD y el contexto modular, la memoria de Anthropic, los artículos de Birgitta Böckeler, y la estructura de carpetas para un harness en proyectos grandes.

Las cifras, umbrales y rankings de este archivo vienen de esa conversación (práctica de industria y los artículos citados). No son mediciones corridas en este repositorio.

## Fuentes nombradas

- Anthropic, *Components of Agent Memory*: https://www.anthropic.com/research/components-of-agent-memory
- Birgitta Böckeler, *Understanding Spec-Driven-Development: Kiro, spec-kit, and Tessl*: https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html
- Birgitta Böckeler, *Context Engineering for Coding Agents*: https://martinfowler.com/articles/exploring-gen-ai/context-engineering-coding-agents.html
- Pieza secundaria citada en la conversación, sin URL propia: *Components of Agent Memory: Dreaming, Short-Term and Long* (explica el artículo de Anthropic).

## Mapa rápido

| Pregunta | Dónde está |
|---|---|
| Qué es y de qué capas se compone | [1](#1-definicion) · [2](#2-seis-capas) |
| Qué hacen los equipos y con qué herramientas | [3](#3-cuatro-enfoques-en-produccion) |
| Dónde rinde más y por qué | [4](#4-eficiencia-por-campo) |
| Patrones y centralización | [5](#5-patrones-de-contexto) · [6](#6-centralizacion) |
| SDD, PDD, ODD, modular: en qué capa caen | [7](#7-metodologias-dentro-del-harness) |
| EDD, hooks, code mode, patologías | [8](#8-conceptos-que-tambien-entran) |
| Prácticas de calle y el combo | [9](#9-practicas-de-calle) · [10](#10-combo-ganador) |
| Qué se descartó y con qué se mide | [11](#11-lo-menos-eficiente-y-como-se-mide) |
| Alternativa por alternativa | [12](#12-alternativas-por-decision) |
| Memoria de 4 capas + híbrido | [13](#13-memoria-de-anthropic-y-el-hibrido) |
| Qué aportan los artículos de Fowler | [14](#14-bockeler-sdd-y-context-engineering) |
| Estructura final de carpetas y bucle | [15](#15-estructura-final-del-harness) |
| Qué quedó sin cerrar | [16](#16-dudas-y-huecos) |

---

## 1. Definición

Un **context harness** (o agent harness) es la infraestructura de software que envuelve a un modelo de lenguaje para decidir:

- qué información entra en la ventana de contexto,
- qué herramientas puede ejecutar,
- cómo persiste su estado,
- cómo se verifican sus salidas.

El modelo es el motor. El harness es el sistema operativo que determina la fiabilidad. No es un prompt largo: es un ciclo de control determinista alrededor de un núcleo probabilístico.

Relación de niveles:

- **Harness** = infraestructura (motor, tuberías, sandbox, ensamblado, verificación).
- **Metodologías** (SDD, PDD, ODD, EDD, contexto modular) = protocolos de trabajo. Dicen qué entra al harness, cómo se escribe la intención y cómo se cierra el resultado.

---

## 2. Seis capas

| Capa | Nombre | Qué hace |
|---|---|---|
| 1 | Ingesta y estado | Captura el mundo (filesystem, base de datos, tickets, historial, variables de entorno) y lo vuelve representación estructurada. |
| 2 | Ensamblador de contexto | Decide qué entra en cada turno. Presupuesto de tokens. Orden para prompt caching: estático primero, dinámico al final. Solo las herramientas relevantes. |
| 3 | Memoria y compactación | Combate el context rot. Corto plazo (hilo), largo plazo (archivos, grafos, vectores), compactación (resumir o podar salidas viejas de herramientas al pasar un umbral, ejemplo citado: 60–70% de la ventana). |
| 4 | Bucle de ejecución y tooling | Ciclo pensar → llamar herramienta → observar. Sandbox (Docker, microVM). Reintentos. Truncado de salidas enormes (un `cat` de 50.000 líneas no puede romper el contexto). |
| 5 | Verificación y guardrails | Antes de dar por bueno: linters, compiladores, tests, esquemas JSON, o un modelo evaluador. |
| 6 | Observabilidad y telemetría | Cada turno, tokens enviados, latencia, llamadas a herramientas, costo. Sirve para reproducir fallos y correr regresión. |

Orden de ensamblado pensado para caché, de menor a mayor frecuencia de cambio:

1. Instrucciones del sistema + herramientas
2. Contexto del proyecto
3. Historial
4. Turno actual

La conversación cita reducciones de latencia y costo de 80–90% en bucles largos cuando esa capa está bien hecha. Es una cifra de la conversación, no una medición local.

---

## 3. Cuatro enfoques en producción

Tendencia citada: los equipos maduros dejan los frameworks pesados que ocultan el prompt final. Prefieren harnesses delgados donde se puede inspeccionar cada byte que entra al modelo.

| Enfoque | Herramientas | Qué hacen en la práctica | Ventaja |
|---|---|---|---|
| Nativos / ligeros (code-first) | SDKs de Anthropic, OpenAI, Gemini + MCP | Bucle `while` propio de 200–500 líneas. Reglas en Markdown del repo (`AGENTS.md`, `CLAUDE.md`). Scripts CLI como herramientas. | Control total, cero abstracciones ocultas, fácil de depurar. |
| Orquestadores de grafos y estado | LangGraph, PydanticAI, Temporal + LLMs | Flujos críticos como máquina de estados. Cada nodo tiene su prompt y contexto aislado. Persistencia y human-in-the-loop. | Determinismo, recuperación ante fallos, control del flujo de negocio. |
| Especializados en código / CLI | Claude Code, Codex CLI, OpenHands, Cursor, Devin | El filesystem y la terminal son la interfaz. El agente busca bajo demanda (`grep`, ripgrep) en lugar de precargar todo por RAG. | Precisión en tareas largas de varios pasos, con verificación real (tests). |
| Harnesses de evaluación | Inspect AI, Promptfoo, Braintrust, SWE-bench | El mismo harness corre contra cientos de casos reales para ver si un cambio de contexto sube o baja la tasa de éxito. | El ajuste de contexto deja de ser a ciegas. |

---

## 4. Eficiencia por campo

La eficiencia depende de si el entorno ofrece **verificación determinista** (el código compila) o **verificación semántica** (soporte, legal).

### Ingeniería de software y DevOps — mayor eficiencia lograda

- Qué funciona: búsqueda agéntica (`grep` / `find`) + sandbox + ciclo cerrado con tests y linters.
- Por qué: el RAG tradicional parte dependencias implícitas. Herramientas de exploración bajo demanda más un verificador determinista (el compilador) permiten autocorrección real.

### Operaciones empresariales y soporte — workflows híbridos

- Qué funciona: grafos deterministas (LangGraph, Temporal) con nodos LLM acotados y herramientas tipadas (MCP / function calling).
- Por qué: el harness impone las reglas de negocio. El LLM solo interpreta o redacta. No decide el flujo completo.

### Investigación, análisis de datos y finanzas

- Qué funciona: sub-agentes con contexto aislado + runtime de código (Python / SQL).
- Por qué: leer 40 documentos en un solo hilo contamina la ventana. El sub-agente devuelve solo hallazgos estructurados.

### Atención al cliente y búsqueda de conocimiento (RAG)

- Qué funciona: búsqueda híbrida (BM25 + embeddings) con reranking, metadatos estrictos y citas obligatorias.
- Por qué: aquí pesan más latencia y costo que la autonomía. El harness optimiza los 5–10 fragmentos que entran al modelo.

---

## 5. Patrones de contexto

El rendimiento se define por cómo se gestiona la entropía del contexto en el tiempo.

### Divulgación progresiva (progressive disclosure)

No se cargan 50 herramientas y 30 páginas al inicio. Se entrega un índice ligero. El modelo pide el detalle o activa un skill cuando la tarea lo requiere. Baja costo y confusión.

### Aislamiento de contexto (sub-agentes)

Si una subtarea genera ruido (explorar un repo, leer logs, investigar en la web), se delega a un sub-agente efímero. Al terminar devuelve un resumen limpio. Su historial ruidoso se descarta.

### Compactación y offloading al filesystem

Las salidas largas van a archivos temporales (`output_123.txt`). En el contexto queda una referencia y las primeras líneas. El historial antiguo se resume preservando decisiones y estado actual.

### Diseño para prompt caching

Capas de menor a mayor cambio: instrucciones + herramientas → contexto del proyecto → historial → turno actual.

---

## 6. Centralización

| Estrategia | Cómo se implementa | Por qué | Riesgo si se abusa |
|---|---|---|---|
| Centralización de reglas (specs-as-code) | Repo o archivos versionados (`AGENTS.md`, esquemas de herramientas, skills compartidos) que consumen todos los agentes. | Consistencia, gobernanza, auditoría. Evita prompts contradictorios entre equipos. | Si el archivo central crece, satura el contexto con reglas que no aplican a la tarea. |
| Centralización de herramientas (MCP / gateway) | Un servidor o gateway expone APIs, autenticación y rate limits de forma uniforme. | Desacopla el harness de las integraciones. Un punto para seguridad, permisos y observabilidad. | Exponer demasiadas herramientas a la vez degrada el tool calling. Hace falta enrutamiento dinámico. |
| Descentralización del estado y la ejecución | Cada sesión o sub-agente corre con estado efímero y contexto local. Solo sincroniza el resultado final (base de datos o repo). | Evita contaminación cruzada y permite paralelizar sin cuello de botella de memoria. | Exige contratos de entrada y salida claros para que los parciales se integren. |

---

## 7. Metodologías dentro del harness

Estas metodologías no reemplazan al harness. Ocupan una capa del ciclo de vida.

| Concepto | Qué es en la práctica | Dónde entra | Por qué importa |
|---|---|---|---|
| **SDD** (Spec-Driven Development) | Especificación formal (requisitos, contratos, casos borde) antes de que el agente ejecute o escriba código. | Ingesta / contrato de entrada. La spec queda como fuente de verdad inmutable en el contexto. | Quita ambigüedad. El verificador tiene un criterio objetivo. |
| **PDD** (Prompt-Driven / Plan-Driven Development) | El prompt o un `PLAN.md` es el artefacto versionado. El código es una compilación de ese plan. | Orquestación. Dos fases: planificar (solo lectura) → ejecutar (escritura). | Evita modificar a ciegas. Aprobación humana barata antes de gastar tokens en ejecución. |
| **ODD** (Outcome-Driven / Observability-Driven Development) | El flujo se diseña alrededor del resultado medible o de las trazas reales, no de los pasos internos. | Verificación y observabilidad. Define qué métrica o prueba de aceptación cierra el bucle. | Si el resultado cumple, la ruta interna es secundaria. |
| **Contexto centralizado y modular** | Núcleo pequeño de reglas globales + módulos independientes (skills, reglas por carpeta o dominio) que se cargan bajo demanda. | Ensamblador de contexto. Enruta y arma solo los módulos de la tarea. | Gobernanza global sin llenar la ventana. |

### Combo de intención (por qué no se elige uno solo)

Se combina **SDD** (restricciones, para evitar atajos) con **ODD** (validar el resultado final sin microgestionar cada paso). El plan (PDD) entra cuando el humano quiere aprobar la ruta antes de ejecutar, o cuando la tarea es mediana y un spec completo es burocracia.

Detalle de cada alternativa, cuándo gana y su debilidad: [sección 12](#12-alternativas-por-decision).

Los tres niveles de ambición del SDD (spec-first, spec-anchored, spec-as-source) y la trampa de tratarlos como una sola cosa: [sección 14](#14-bockeler-sdd-y-context-engineering).

---

## 8. Conceptos que también entran

### EDD (Eval-Driven Development)

Equivalente al TDD para el harness. Antes de cambiar un prompt, una herramienta o la arquitectura, se escriben evaluaciones con casos reales. Ningún cambio de contexto pasa si baja la puntuación de la suite.

### Lifecycle hooks

Scripts tradicionales (Bash, Python) que el harness corre solo, sin pedir permiso al LLM:

- **PreToolUse** — bloquear comandos peligrosos.
- **PostToolUse** — formateador o linter después de cada edición.
- **Stop** — impedir que el agente termine si los tests fallan.

Sirven para lo que no puede quedar en un Markdown esperando obediencia.

### Code mode (programmatic tool calling / CodeAct)

En lugar de 40 herramientas JSON y 15 idas y vueltas, el harness da un runtime donde el agente escribe un script corto que llama APIs, filtra y devuelve solo el resultado limpio.

### Patologías que el harness intenta evitar

| Patología | Qué pasa |
|---|---|
| Context rot | Al crecer la conversación, el modelo pierde precisión sobre instrucciones dadas al principio. |
| Context poisoning | Una alucinación o un error de herramienta queda en el historial y los turnos siguientes construyen sobre esa premisa falsa. |
| Context clash | Dos documentos o reglas inyectadas se contradicen. El modelo oscila o se bloquea. |
| Lost in the middle | Al subir el volumen de texto irrelevante cae el razonamiento multi-salto, aunque la ventana anunciada sea de 1M+ tokens. La longitud efectiva es menor que la anunciada. |
| Reward hacking | Bajo ODD puro, el agente toma atajos o rompe efectos colaterales para pasar la métrica. |
| Verschlimmbesserung | Empeorar algo al intentar mejorarlo: tantas specs Markdown que revisarlas pesa más que revisar el código. |
| Ilusión de control | Un archivo de reglas no garantiza que el LLM haga X. Solo sube la probabilidad. |
| Teléfono descompuesto | En un enjambre conversacional, si cada paso tiene ~90% de fiabilidad, tras 10 pasos la probabilidad de éxito cae a \(0.9^{10} \approx 35\%\). |
| Efecto manta corta | Arreglar un prompt para un caso y romper diez. Lo detecta el EDD. |

### Quién decide cargar el contexto

Eje de *Context Engineering for Coding Agents*. Determina si la carga es determinista o probabilística.

| Quién decide | Naturaleza | Ejemplos | Ventaja / riesgo |
|---|---|---|---|
| El software del harness | Determinista | `CLAUDE.md` / `AGENTS.md` al inicio, rules por ruta (`**/*.ts`), hooks. | Predecible. La regla o el script corre siempre en ese punto. |
| El humano | Manual | Slash commands (`/code-review`, `/prep-commit`). | Control de cuándo inyectar un prompt largo. Frena la automatización. |
| El LLM | Probabilístico | Skills (lazy loading), servidores MCP, sub-agentes. | Necesario para autonomía y ventanas ligeras. No hay garantía de que lo cargue. |

### Tipos de contexto reusable

- **Instructions** — qué hacer en una tarea puntual (ejemplo: escribir un test E2E).
- **Guidance / rules** — convenciones permanentes y guardrails (ejemplo: usar yarn, no npm).
- **Context interfaces** — le enseñan al modelo cómo ir a buscar más contexto: tools nativas, MCP, skills.
- **AI-friendly codebase** — el código del repo sigue siendo el contexto más potente. Un código limpio reduce la necesidad de archivos de reglas.

### Memory bank vs spec

Separación de Böckeler. Se mezclan con frecuencia y no son lo mismo.

| Artefacto | Alcance | Ejemplos de nombre |
|---|---|---|
| Memory bank | Transversal a todas las sesiones del repo: reglas, arquitectura, convenciones. | Kiro: Steering (`product.md`, `tech.md`). spec-kit: Constitution. En este diseño: `AGENTS.md` + `memory/`. |
| Spec | Solo la funcionalidad o el cambio que se está construyendo ahora. | `specs/active/feat-pagos.md`. |

### Otros nombres que aparecen en el flujo

- **Agentic search** — el agente sigue pistas con `grep` / ripgrep / lectura dirigida, en lugar de similitud semántica de chunks.
- **Ralph Wiggum loop** — script externo `while`: ventana fresca por iteración, lee la spec, toma una tarea, implementa, corre tests, commit, muere.
- **Scratchpad / diario** — `progress.md`, `TODO.md`, `decisions.log`. Estado en disco para poder matar la sesión y continuar en una ventana limpia.
- **Reglas jerárquicas por proximidad** — `AGENTS.md` en la raíz + `AGENTS.md` (o rules) en subcarpetas. Solo se inyecta la regla de la carpeta que se está tocando.
- **Tool search / presupuesto visible** — comandos tipo `/context` y búsqueda de herramientas para no saturar la ventana.
- **HITL (human-in-the-loop)** — parada humana. En el combo va al principio (aprobar spec o plan) y en acciones irreversibles, no en cada paso intermedio.
- **Prompt caching** — ver sección 2.
- **Pass@1, pass^k, $ / resolved task** — ver sección 11.

---

## 9. Prácticas de calle

Lo que la conversación marca como más usado por ensayo y error, no por papers.

1. **Memoria en archivos planos.** El agente lee y actualiza `progress.md`, `TODO.md` o `decisions.log`. Cuando el contexto se llena, se mata la sesión y se abre una limpia que solo lee esos archivos.
2. **Bucles autónomos con reinicio** (tipo Ralph Wiggum). Una tarea por ventana. Elimina el context rot de esa tarea.
3. **Reglas jerárquicas por proximidad.** Núcleo mínimo en la raíz. Detalle en la carpeta del dominio.
4. **Skills que absorben otras interfaces.** Una carpeta con `SKILL.md` + scripts y docs, cargada bajo demanda, está reemplazando slash commands, reglas modulares y muchos servidores MCP cuando basta un CLI y la explicación de cómo usarlo.
5. **Empezar vacío y crecer por evidencia.** No copiar reglas gigantes de internet. Añadir una regla solo cuando el agente repite un error real.
6. **Promoción a determinismo.** Si una instrucción en Markdown se repite porque el modelo sigue fallándola, se borra del texto y se convierte en hook.

### Combo que los equipos apilan (versión corta, antes de Anthropic y Böckeler)

1. SDD para definir qué construir.
2. Contexto modular para dar solo las reglas y herramientas de esa área.
3. TDD + lifecycle hooks como verificador dentro del bucle.
4. Reinicio de contexto + archivos de progreso para lo que no cabe en una ventana.

---

## 10. Combo ganador

Arquitectura citada como la más eficiente en producción hoy:

**SDD + contexto modular (divulgación progresiva) + aislamiento/reinicio de contexto + verificación determinista (TDD/hooks) + EDD.**

Con las capas de memoria de Anthropic y el filtro de Böckeler, el flujo operativo queda así:

1. **Entrada (SDD, spec-first escalado).** Spec clara de objetivo y restricciones. Spec completa solo si la tarea es mediana o grande. Tarea pequeña: prompt directo o `light-plan`.
2. **Contexto en vivo (híbrido centralizado + modular).** Capa 4 siempre inyectada (reglas globales + índice). Capa 3 bajo demanda.
3. **Ejecución (reinicio + notas de trabajo).** Subtareas en ventanas limpias. Progreso y notas en disco. El hilo principal no acumula el ruido de exploración.
4. **Verificación (TDD + hooks).** Validadores deterministas bloquean el cierre si falla lo formalizable. LLM-as-a-judge solo para lo semántico. HITL al aprobar spec/plan y en acciones irreversibles.
5. **Aprendizaje entre sesiones (dreaming sobre transcripts).** Proceso offline que audita sesiones, purga reglas obsoletas y propone una versión nueva de la wiki. No muta la memoria en vivo.
6. **Control de calidad (EDD).** La suite comprueba que el cambio de memoria, de prompt o de compactación no baje la tasa de éxito ni dispare el costo.

### Por qué cada pieza cubre el punto ciego de la anterior

| Pieza | Falla que neutraliza |
|---|---|
| SDD | Ambigüedad inicial. El modelo deja de gastar turnos adivinando requisitos. |
| Modular + divulgación progresiva | Ventana obesa. Objetivo citado: por debajo del 40–50% de la capacidad efectiva. Índice primero, detalle bajo demanda. Aprovecha caché. |
| Aislamiento y reinicio + estado en disco | Context rot y ruido de exploración. Cada subtarea corre con la precisión del primer turno. |
| TDD + hooks | Falta de autocorrección objetiva y la ilusión de control. El compilador no alucina. |
| EDD | Efecto manta corta. Un arreglo local no puede romper la suite histórica. |
| Dreaming (añadido después) | Memoria entre sesiones que engorda y se contradice. Menos notas de alto valor rinden más que cientos de archivos viejos. |

La superioridad citada no viene de un modelo más caro. Viene de sacar del modelo lo que el modelo hace mal: recordar restricciones largas, no envenenarse con errores propios y juzgar su propio trabajo cuando existe un verificador exacto.

Regla práctica de cierre: a mayor complejidad y duración, menos memoria conversacional y más estructura externa (spec, estado en disco, verificadores).

---

## 11. Lo menos eficiente y cómo se mide

### Enfoques descartados como default

| Enfoque | Por qué falla |
|---|---|
| Context stuffing (volcar todo en ventanas gigantes) | La longitud efectiva es menor que la anunciada. Sube el rot y el lost-in-the-middle. Cae el seguimiento de instrucciones. |
| RAG solo por embeddings en tareas técnicas | Los chunks fijos rompen dependencias implícitas. La búsqueda agéntica gana en benchmarks de ingeniería porque sigue pistas reales. |
| Enjambres conversacionales sin estado determinista | Explosión de tokens y errores compuestos (~35% tras 10 pasos al 90%). Funcionan cuando son sub-agentes aislados con contratos, bajo un orquestador. |
| Decenas de herramientas JSON a la vez | Más de 15–20 definiciones confunden la selección, aumentan errores de parámetros y queman tokens por turno. Code mode o enrutamiento dinámico usan menos turnos. |
| Sesiones maratónicas sin compactación ni reinicio | El error temprano queda anclado (poisoning) y sesga todo lo posterior. |
| Compactación repetida como única memoria | Es compresión con pérdida. Tras 3 o 4 resúmenes seguidos se pierden restricciones. |
| Memoria vectorial / grafos para estado operativo | Útil para preferencias de un usuario. Poco fiable para un hecho exacto que puede estar desactualizado (Mem0, Zep citados como ejemplos). |
| SDD completo en un bug chico | Genera historias y criterios de aceptación de más. Revisar Markdown pesa más que revisar el diff. |
| Spec-as-source como default | Hereda la rigidez del MDD (generar código desde UML/DSL) más el no-determinismo del LLM. |
| Copiar configuraciones ajenas | Mete contradicciones y ruido que este repo no necesita. |

### Métricas para comparar harnesses

No se compara por impresión ("se siente más listo").

| Métrica | Qué mide | Dónde se cita |
|---|---|---|
| Tasa de resolución (Pass@1) | Issues reales resueltos. Un mejor harness, mismo modelo, sube del orden de 10 a 25 puntos. | SWE-bench Verified, Terminal-Bench. |
| Costo por tarea resuelta | Tokens de entrada + salida + caché, y turnos, hasta una solución válida. Resolver 80% a $0.40 gana a resolver 82% a $6.00. | Costo interno / traces. |
| Longitud efectiva de contexto | A partir de cuántos tokens cae la precisión, incluso sin coincidencia léxica exacta. | RULER, NoLiMa. |
| Fiabilidad de herramientas y políticas | Si respeta reglas de negocio y si el mismo caso es estable al repetirlo (pass^k). | τ-bench (Tau-bench), BFCL. |
| Tasa de regresión interna | Porcentaje de casos históricos que siguen pasando tras cambiar prompt, herramienta o compactación. | Suite EDD propia. |

### Comparativa resumida

| Arquitectura | Precisión en tareas complejas | Costo / tokens | Resistencia al rot | Depurabilidad | Mejor caso |
|---|---|---|---|---|---|
| Combo ganador | Muy alta (autocorrección real) | Alta (contexto limpio + caché) | Muy alta (ventanas frescas) | Alta (trazas y contratos) | Software, DevOps, flujos críticos multi-paso. |
| RAG tradicional (embeddings + top-k) | Media / baja | Muy alta (pocos tokens por consulta) | Alta (contexto corto y fijo) | Media | Soporte, Q&A, búsqueda de baja latencia. |
| Multi-agente conversacional libre | Inestable | Muy baja | Media | Muy baja | Lluvia de ideas, simulación, exploración sin contrato. |
| Prompt monolítico / chat largo | Baja al crecer la tarea | Baja (reprocesa ruido) | Muy baja | Alta (un solo hilo) | Prototipos de 1 a 3 turnos, redacción simple. |

---

## 12. Alternativas por decisión

Elegir mal una sola capa tira el sistema aunque el resto esté bien. Ejemplo citado: contexto centralizado monolítico dentro de un flujo ODD.

### 12.1 Contrato de intención

| Alternativa | En qué consiste | Cuándo funciona mejor | Debilidad |
|---|---|---|---|
| SDD | Spec formal antes de ejecutar: requisitos, contratos, casos borde. | Software, sistemas complejos, errores caros. | Esfuerzo inicial alto. Excesivo para lo trivial o exploratorio. |
| PDD | El artefacto central es un plan de pasos (`PLAN.md`) o un prompt que guía el cómo. | Tareas medianas, prototipos, cuando el humano quiere aprobar la ruta. | Si el plan omite un borde, el agente lo ejecuta al pie de la letra y falla al final. |
| ODD | Solo el resultado medible (KPI, test de aceptación). Libertad total de método. | Optimización, análisis, problemas con varias soluciones válidas y un verificador fuerte. | Reward hacking. |

**En el combo:** SDD fija restricciones. ODD valida el cierre. PDD (plan ligero) sustituye al spec completo cuando la tarea es chica.

### 12.2 Organización del contexto

| Alternativa | En qué consiste | Cuándo funciona mejor | Debilidad |
|---|---|---|---|
| Centralizado monolítico | Un system prompt o un archivo maestro con todas las reglas. | Proyectos chicos o un agente de un solo propósito. | Escala mal: rot y clash. |
| Modular (skills, bajo demanda) | Módulos independientes que se cargan cuando la tarea los invoca. | Plataformas multi-dominio, muchos flujos. | Si el agente no sabe que el módulo existe, no lo carga. Hace falta índice. |
| Jerárquico (por proximidad) | Global mínimo en la raíz + archivos en subcarpetas según dónde trabaja el agente. | Monorepos, sistemas por área. | Depende de que el árbol de carpetas esté limpio. |

**En el combo:** núcleo central mínimo (reglas universales) + carga modular o jerárquica para todo lo demás.

### 12.3 Estado y memoria

| Alternativa | En qué consiste | Cuándo funciona mejor | Debilidad |
|---|---|---|---|
| Reinicio + archivos planos | Cada subtarea en ventana limpia. Estado en `progress.md`, `TODO.md`, git. | Tareas largas: programación, migraciones, investigación. | Rompe el chat continuo. El formato del archivo de estado tiene que estar diseñado. |
| Compactación (summarization) | Al umbral (ejemplo 70%), un LLM resume turnos viejos y tira salidas crudas. | Sesiones interactivas con humano que no se pueden cortar. | Con pérdida. Tras varios pases se van detalles y restricciones. |
| Vectorial / grafos | Embeddings o grafos (Mem0, Zep) recuperan recuerdos entre sesiones. | Asistente personal, soporte recurrente, CRM. | Malo para estado operativo exacto. Puede traer dato viejo o irrelevante. |

**En el combo:** reinicio + disco para ejecución autónoma. Compactación solo en la interfaz conversacional con el humano. Vectorial no es el almacén de verdad operativa.

### 12.4 Interfaz de herramientas

| Alternativa | En qué consiste | Cuándo funciona mejor | Debilidad |
|---|---|---|---|
| JSON tool calling / MCP | Esquemas estrictos, a menudo detrás de un servidor MCP. | Empresa: permisos, auditoría, APIs de negocio (CRM, pagos, correo). | Más de 15–20 herramientas degrada la selección y cuesta miles de tokens por turno. |
| CLI / Bash | `grep`, `jq`, `curl`, scripts locales, dentro de sandbox. | Software, DevOps, logs y archivos. | Exige aislamiento (contenedor o microVM) para no correr comandos destructivos. |
| Code mode (CodeAct) | Un script corto encadena APIs, filtra y devuelve el dato final. | Análisis de datos, muchas APIs, JSON masivo. | Hace falta un runtime seguro para código generado. |

**En el combo:** MCP/JSON para acciones críticas con control de acceso. CLI o code mode para exploración y filtrado, para no meter crudo en la ventana.

### 12.5 Verificación

| Alternativa | En qué consiste | Cuándo funciona mejor | Debilidad |
|---|---|---|---|
| Determinista (TDD, linters, hooks) | Script, compilador, esquema o test devuelve éxito o error exacto. | Código, SQL, datos, formatos, validación financiera. | No juzga tono, claridad, persuasión ni criterio legal. |
| LLM-as-a-judge | Un segundo modelo, con rúbrica y contexto limpio, evalúa la salida. | Redacción, soporte, resúmenes, auditoría de políticas en lenguaje natural. | Probabilístico. Suma latencia y costo. Hay que calibrarlo contra ejemplos humanos (EDD). |
| HITL | El flujo se detiene para aprobar, corregir o rechazar. | Acciones irreversibles y aprobación de specs. | Si se pide en cada paso, se pierde la automatización. |

**En el combo:** determinista en todo lo formalizable. Judge solo en lo semántico. HITL al inicio (spec/plan) y en lo irreversible.

---

## 13. Memoria de Anthropic y el híbrido

Anthropic define memoria de agente como conocimiento adquirido por experiencia que persiste **entre sesiones**. No es la compactación dentro de un mismo chat.

Es un embudo: se guarda mucho abajo y se carga muy poco arriba. La conversación lo presenta como la forma concreta del híbrido centralizado + modular.

| Capa | Nombre | Qué contiene | Formato habitual | Cuándo se carga |
|---|---|---|---|---|
| 4 | Injected context (centralizado) | Las pocas reglas globales y el índice maestro que todo turno debe ver. | `instructions.md` + `MEMORY.md` / `index.md`. Pequeño, ejemplo citado: <200 líneas. | Cada sesión, antes del primer prompt. |
| 3 | Memory representations (modular) | Conocimiento consolidado en páginas temáticas o una wiki enlazada. | Carpeta Markdown (`notes/dominio.md`). | Bajo demanda, cuando el índice apunta o el agente busca (`grep`). |
| 2 | Memory notes (trabajo) | Apuntes que el agente decide guardar durante una ejecución. | Archivos temporales en el directorio de memoria. | Se revisan en el siguiente ciclo de consolidación. |
| 1 | Transcripts (crudo) | Registro completo: mensajes, llamadas a herramientas, resultados. | Logs de la plataforma. | Nunca en vivo. Solo los lee el proceso de dreaming. |

### Dreaming (consolidación offline)

Proceso en segundo plano, inspirado en la consolidación de memoria durante el sueño. Revisa entre 1 y 100 transcripciones pasadas junto con la memoria actual. Fusiona duplicados, corrige notas contradichas por evidencia y promueve patrones probados a las capas de arriba.

Regla de ingeniería: **no muta la memoria original**. Genera una versión nueva para auditarla o descartarla antes de reemplazar la anterior.

Hallazgo citado: menos memoria es mejor. Cientos de archivos desactualizados degradan al agente. Pocas notas de alto valor (reglas validadas, errores, estrategias) suben el rendimiento.

### Cómo resuelve el híbrido

- 100% centralizado se vuelve obeso y confunde.
- 100% modular falla si el agente no sabe qué módulos existen.
- **Núcleo (capa 4):** gobernanza universal (seguridad, estilo, arquitectura base) + índice corto de módulos. Costo fijo bajo. Máximo prompt caching.
- **Periferia (capa 3):** skills, reglas por carpeta, wiki, decisiones técnicas, en Markdown separado. El agente los abre con herramientas de archivos solo cuando la tarea lo pide.

---

## 14. Böckeler: SDD y context engineering

Los dos artículos bajan los conceptos a herramientas reales y marcan dónde el exceso de ingeniería empeora el flujo.

### 14.1 Tres niveles de SDD

SDD no es una sola cosa. Confundir los niveles produce burocracia.

| Nivel | Qué significa |
|---|---|
| Spec-first | Se escribe la spec antes de codificar para guiar **esta** tarea. Es el nivel práctico y el que la conversación toma como default. |
| Spec-anchored | La spec sigue viva después, para evolucionar y mantener esa funcionalidad. |
| Spec-as-source | La spec es el único fuente que edita el humano. El código se compila desde la spec y lleva avisos del tipo `// GENERATED FROM SPEC - DO NOT EDIT`. |

### 14.2 Tres herramientas comparadas

| Herramienta | Nivel real | Flujo | Distintivo |
|---|---|---|---|
| Kiro | Spec-first | Requirements → Design → Tasks | Ligero. 3 archivos Markdown. Historias de usuario y criterios GIVEN/WHEN/THEN. Steering = memory bank (`product.md`, `tech.md`). |
| GitHub spec-kit | Spec-first (aspira a anchored) | Constitution → Specify → Plan → Tasks | CLI, plantillas, checklists internos ("definition of done") por rama. Muy personalizable. Constitution = memory bank. |
| Tessl | Spec-anchored / spec-as-source | Mapeo 1:1 de archivo `.spec` a código (`tessl build`) | Etiquetas `@generate`, `@test`. Interfaces de API explícitas. También puede actuar como servidor MCP. |

### 14.3 Alertas sobre SDD

- Un solo flujo no sirve para todos los tamaños. spec-kit o Kiro en un bug chico puede producir 4 historias y 16 criterios de aceptación que no hacían falta. El rigor escala con el tamaño del cambio.
- **Verschlimmbesserung:** demasiados Markdown repetitivos. Revisar specs pesa más que revisar código.
- **Fantasma del MDD:** spec-as-source puede heredar la rigidez del model-driven development más el no-determinismo del LLM.
- **Falsa sensación de control:** plantillas y checklists no garantizan que el agente los siga. A menudo ignora notas de investigación y duplica clases que ya existían.

### 14.4 Context engineering: taxonomía

El artículo ordena rules, skills, MCP, hooks y subagents en dos ejes: qué tipo de contexto es, y quién decide cargarlo. El segundo eje está en la [sección 8](#quien-decide-cargar-el-contexto).

Principios operativos que saca:

- Convergencia hacia skills (carpeta `SKILL.md` + scripts). Absorben slash commands, reglas modulares y MCP cuando un CLI alcanza.
- Transparencia del presupuesto (`/context`, tool search) para no saturar.
- Construcción iterativa: empezar casi vacío. Añadir una regla cuando hay un error recurrente.
- Ilusión de control: el sistema sigue siendo probabilístico.

### 14.5 Cómo afinan el combo

1. Quedarse en **spec-first** y escalar el rigor con el tamaño. Tarea chica: prompt o plan breve.
2. Separar **memory bank** (núcleo, `AGENTS.md`, capa 4) de **specs** de tarea. Reglas por ruta y skills viven en la capa 3.
3. Empujar lo crítico al lado determinista: formateo, seguridad, tests y logging van a hooks o a reglas disparadas por software, no a un párrafo que el modelo "debería" obedecer.
4. Crecer por evidencia (fallos reales, dreaming, EDD), no por copiar configs.

---

## 15. Estructura final del harness

Diseñada para proyectos grandes. Es infraestructura independiente del código de negocio. Separa lo determinista (software y scripts) de lo probabilístico (LLM). Mantiene la ventana por debajo del 50% de su capacidad efectiva. El presupuesto de la capa siempre inyectada (núcleo + índice + definiciones MCP) se audita para que no pase el 15–20% de la ventana inicial; si pasa, el contenido se mueve a `skills/` o a `rules/`.

Esos porcentajes son heurísticas de la conversación.

### 15.1 Topología

El núcleo mínimo vive en la raíz. El resto va en `.harness/` (o `.agents/`), versionado con el repo.

```text
proyecto-grande/
├── AGENTS.md                     # [Capa 4] Núcleo centralizado (<150 líneas) + índice maestro
├── .harness/
│   ├── rules/                    # Reglas modulares por ruta (carga determinista)
│   │   ├── backend-api.md        # scope: src/api/**/*.ts
│   │   ├── database.md           # scope: db/migrations/**/*.sql
│   │   └── security.md           # scope: **/*auth*
│   │
│   ├── skills/                   # Divulgación progresiva (el LLM carga bajo demanda)
│   │   ├── deploy-staging/
│   │   │   ├── SKILL.md          # Instrucciones + cuándo activarlo
│   │   │   └── deploy.sh         # Script CLI (reemplaza MCP innecesario)
│   │   └── jira-sync/
│   │       └── SKILL.md
│   │
│   ├── specs/                    # SDD escalable (spec-first según tamaño)
│   │   ├── templates/
│   │   │   ├── light-plan.md     # Bugs o cambios pequeños (PDD rápido)
│   │   │   └── full-spec.md      # Features grandes (SDD completo)
│   │   └── active/               # Specs de la tarea en curso
│   │       └── feat-pagos.md
│   │
│   ├── memory/                   # 4 capas de Anthropic
│   │   ├── index.md              # [Capa 4] Mapa ligero de memoria consolidada
│   │   ├── wiki/                 # [Capa 3] Conocimiento modular entre sesiones
│   │   │   ├── arquitectura.md
│   │   │   └── errores-comunes.md
│   │   ├── working/              # [Capa 2] Estado vivo para reinicio
│   │   │   ├── progress.md       # Estado exacto de la tarea actual
│   │   │   └── notes.md          # Apuntes temporales de la sesión
│   │   └── transcripts/          # [Capa 1] Logs crudos (el agente en vivo no los lee)
│   │
│   ├── agents/                   # Sub-agentes con contexto aislado
│   │   ├── explorer.md           # Solo lectura (grep / ripgrep)
│   │   ├── reviewer.md           # Segunda opinión sin el sesgo del hilo principal
│   │   └── tester.md             # TDD / E2E
│   │
│   ├── hooks/                    # Control 100% determinista
│   │   ├── pre-tool.sh           # Bloquea comandos peligrosos o ediciones prohibidas
│   │   ├── post-edit.sh          # Linter / formatter tras cada edición
│   │   └── on-stop.sh            # Impide cerrar si los tests fallan
│   │
│   ├── tooling/                  # Interfaces externas
│   │   ├── mcp.json              # Solo los MCP que de verdad hacen falta (auth / APIs)
│   │   └── sandbox.Dockerfile    # Aislamiento para CLI y code mode
│   │
│   └── evals/                    # EDD + dreaming
│       ├── datasets/             # Casos reales y bugs históricos
│       ├── run-evals.ts          # Regresión: tasa de éxito, costo, turnos
│       └── dream-consolidate.ts  # Offline: audita transcripts y propone wiki nueva
```

### 15.2 Cada pieza: para qué, qué concepto, con qué se construye

| Componente | Para qué | Conceptos | Herramientas / estándares |
|---|---|---|---|
| `AGENTS.md` | Reglas universales (stack, comandos de build/test, restricciones críticas) e índice hacia `.harness/`. | Memory bank / constitution, capa 4, prompt caching. | `AGENTS.md` / `CLAUDE.md`. Tope citado: <150 líneas. |
| `rules/` | Convenciones solo cuando el archivo abierto coincide con un glob. No infla el núcleo. | Híbrido jerárquico/modular. Carga determinista por el software. | Path-scoped rules (Claude Code, Cursor, Copilot). |
| `skills/` | Procedimientos, docs de API y CLI que el modelo abre solo si la tarea lo exige. | Divulgación progresiva, context interfaces. | `SKILL.md` + Bash/Python. |
| `specs/` | Contrato de intención antes de ejecutar. El rigor escala con el tamaño. | SDD spec-first (grande), PDD (mediano/chico), ODD en los criterios de aceptación. | Plantillas Markdown tipo Kiro / spec-kit. |
| `memory/` | Tareas largas sin rot (`working/`) y aprendizaje entre sesiones (`wiki/`). | 4 capas, reinicio, offloading a disco. | Markdown plano + git. |
| `agents/` | Exploración, auditoría o tests en otra ventana. Devuelven un resumen estructurado. | Aislamiento, sub-agentes, modelos distintos por rol. | Subagents nativos. LangGraph o Temporal si el pipeline de negocio lo exige. |
| `hooks/` | Validación obligatoria sin depender de que el LLM recuerde. | Lifecycle hooks, TDD, guardrails reales. Sale de la ilusión de control. | Shell/Node/Python + eslint, ruff, pytest. |
| `tooling/` | APIs externas con permiso, y un sitio donde explorar o filtrar datos masivos. | MCP, agentic search, code mode, sandbox. | Servidores MCP, Docker / E2B / microVMs. |
| `evals/` | Mide si un cambio del harness mejora o empeora, y consolida memoria en background. | EDD, dreaming, observabilidad. | Promptfoo, Inspect AI, Braintrust, OpenTelemetry. |

### 15.3 Bucle en tiempo de ejecución

1. **Ensamblado con prioridad de caché.** Orden fijo de estabilidad: `[AGENTS.md + memory/index.md + catálogo de skills]` (estático, cacheable) → `[rules/ de la ruta + spec activa]` → `[working/progress.md]` → `[turno actual]`.
2. **Enrutamiento por tamaño.** Tarea chica: `light-plan.md`, sin SDD completo. Tarea grande: aprobación humana de `full-spec.md` antes de escribir código.
3. **Ejecución aislada.** Exploración o logs largos van al sub-agente `explorer` (ripgrep). Devuelve hallazgos limpios. Salidas grandes de terminal se truncan y se vuelcan a disco.
4. **Control determinista en cada paso.** `pre-tool.sh` valida permisos. `post-edit.sh` formatea y corre linters. `on-stop.sh` bloquea el cierre si los tests de la spec no pasan.
5. **Reinicio por subtarea.** Al cerrar un ítem del plan, el agente actualiza `working/progress.md`, hace commit, y el harness destruye la ventana. La siguiente subtarea arranca limpia.
6. **Ciclo offline.** `dream-consolidate.ts` lee `memory/transcripts/`, purga lo obsoleto y propone una versión nueva de `memory/wiki/`. Antes de fusionar cambios del harness, `run-evals.ts` verifica que no haya regresión de resolución ni de costo por tarea.

### 15.4 Principios de mantenimiento

- Empezar vacío. Una línea entra en `AGENTS.md` o en `rules/` solo ante un error recurrente real.
- Auditar el presupuesto de la capa 4. Si núcleo + índice + MCP pasan el 15–20% de la ventana inicial, mover contenido a `skills/` o `rules/`.
- Si una instrucción se repite en Markdown porque el modelo no la cumple, borrarla del texto y convertirla en hook.
- No usar el mismo rigor de spec para un bug de una línea y para una funcionalidad grande.
- No copiar paquetes de reglas ajenos.
- Dreaming propone una versión nueva. No pisa la memoria viva. EDD decide si esa versión entra.

### 15.5 Qué es determinista y qué sigue siendo probabilístico

| Determinista (el software lo garantiza) | Probabilístico (el modelo puede no hacerlo) |
|---|---|
| Inyectar `AGENTS.md` y `memory/index.md` al inicio | Abrir un skill porque "debería" saber que existe |
| Activar `rules/` por glob de la ruta | Elegir el sub-agente correcto |
| Correr pre-tool, post-edit y on-stop | Redactar una spec que cubra el borde que nadie escribió |
| Truncar salidas y volcarlas a disco | No envenenarse si un error ya quedó en el hilo |
| Bloquear el cierre si el test falla | LLM-as-a-judge sobre tono o criterio |
| No cargar transcripts en el turno vivo | — |

Por eso lo que no puede fallar no vive en un párrafo.

---

## 16. Dudas y huecos

Quedaron abiertas en la conversación. No están resueltas por este documento.

1. **Umbrales sin medición local.** 40–50% de capacidad efectiva, 15–20% para la capa 4, 60–70% como disparador de compactación, <150 líneas en `AGENTS.md`, <200 líneas en el índice de memoria, tope de 15–20 herramientas JSON. Son heurísticas citadas, no números de este repo.
2. **El combo no se corrió aquí.** Los 10–25 puntos en SWE-bench, el ejemplo $0.40 vs $6.00 y el \(0.9^{10}\) son argumentos de la conversación, no una suite ejecutada sobre CONEP.
3. **Cuándo una spec-first pasa a spec-anchored.** El default es spec-first. No hay regla de promoción: qué spec se queda viva después del merge y quién la actualiza cuando el código diverge.
4. **Algoritmo de dreaming incompleto.** Se sabe que corre offline, lee de 1 a 100 transcripts, no muta in place y prefiere pocas notas. No están los criterios de promoción, el umbral para borrar una nota, ni quién aprueba el reemplazo (humano, EDD automático, o ambos).
5. **Fallback si el LLM no carga el skill.** El híbrido depende de un índice, pero la carga del módulo sigue siendo probabilística. No hay mecanismo determinista de respaldo definido (por ejemplo, forzar un skill por tipo de tarea).
6. **El motor no está elegido.** La carpeta `.harness/` está especificada. No está decidido qué proceso la ejecuta: Cursor, Claude Code, un bucle propio de 200–500 líneas, o un grafo (LangGraph / Temporal) para los pipelines de negocio.
7. **Cuándo escalar de archivos a un orquestador de grafos.** El diseño final privilegia Markdown + hooks. LangGraph y Temporal quedan como opción "si el pipeline lo exige", sin criterio de corte.
8. **Reward hacking en la mezcla SDD + ODD.** SDD debería cerrar los atajos, pero no hay lista de qué cuenta como criterio de aceptación débil.
9. **Contrato del archivo de estado.** `progress.md` y `notes.md` existen en el árbol. No hay esquema de campos obligatorio para que un reinicio retome sin ambigüedad.
10. **Política de truncado.** Se dice "primeras líneas + archivo". No hay N de líneas, ni qué se conserva siempre (errores, códigos de salida).
11. **HITL concreto.** Se ubica al aprobar spec/plan y en acciones irreversibles. La lista de acciones irreversibles depende del dominio y no está hecha.
12. **AI-friendly codebase.** Böckeler lo marca como el contexto más potente y la estructura de carpetas no tiene checklist ni hook que lo vigile.
13. **Calibración del judge.** Se dice que hay que calibrarlo contra ejemplos humanos vía EDD. No hay rúbrica ni dataset de calibración.
14. **Dónde viven los transcripts.** Capa 1, ignorados en vivo. No está dicho si entran a git, cuánto se retienen, ni cómo se anonimizan.
15. **Nombre del directorio.** `.harness/` y `.agents/` aparecen como equivalentes. No se eligió uno.
