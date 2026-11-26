# Ensamblado de contexto

## Orden (invariante, con test golden)

| Bloque | Contenido | ¿Cacheable? |
|---|---|---|
| 1 | system + tools + `AGENTS.md` + `memory/index.md` + catálogo de skills (`name` + `description`) | Sí |
| 2 | reglas cuyo glob coincide con las rutas tocadas + skills forzadas + spec activa | No |
| 3 | `working/progress.md` | No |
| 4 | turno actual | No |

De menor a mayor frecuencia de cambio. El bloque 1 **no depende de la tarea**: un test falla si algo dinámico se cuela ahí (rompería el prompt caching).

## Carga: quién decide

| Decide | Qué | Garantía |
|---|---|---|
| Software | `AGENTS.md`, reglas por glob, skills forzadas por `skills.toml`, hooks | Determinista |
| Humano | slash commands, aprobar spec/plan | Manual |
| Modelo | abrir el cuerpo de una skill, pedir un sub-agente | Probabilístico (por eso existe el fallback de `skills.toml`) |

## Presupuesto (`harness.toml` → `[budget]`)

- `effective_ratio` (0.5): tope del contexto ensamblado respecto de la ventana.
- `always_on_max_ratio` (0.15): tope de la capa siempre-inyectada. `harness audit` lo mide y falla indicando qué mover a `skills/` o `rules/`.
- Si el total excede el presupuesto se omite primero lo menos crítico del bloque 2 (reglas → skills → spec). Lo estático nunca se omite. Cada omisión queda registrada con su razón.

## Reglas por glob y skills forzadas

- Reglas: `.harness/rules/*.md` con `scope:` en el frontmatter (lista de globs; soporta `**` y `{a,b}`).
- Skills: el catálogo siempre va; el **cuerpo** entra solo si `skills.toml` la fuerza por `task_type` o `glob`.
- Los transcripts (capa 1 de memoria) **no pueden entrar**: el ensamblador lanza `ForbiddenSourceError`.

Ver el resultado real: `harness assemble --task "..." --paths a.py b.py` o la vista **Context Inspector**.
