# Adoptar el harness en otro repo

## Dos clases de archivo

**Invariantes** (se copian, no se reescriben): hooks, agentes, plantillas de specs, `policy.toml`, `.claude/settings.json`, el paquete `backend/src/harness`.

**Capas del proyecto** (lo único que cambia entre repos):

| Capa | Pregunta | Dónde |
|---|---|---|
| Reglas y comandos | ¿Qué está permitido y cómo se corre? | `AGENTS.md` |
| Cómo se escribe código aquí | ¿Qué patrón seguir? | `.harness/skills/`, `.harness/rules/` |
| Qué es verdad en el dominio | ¿Qué significa un dato y de dónde sale? | `docs/knowledge/` |

Un *context gap* nombra la capa. Nunca se arregla metiendo una regla del proyecto en el prompt de un agente.

## Pasos

1. `./scripts/bootstrap-harness.sh /ruta/al/otro/repo` (copia los invariantes y crea el árbol vacío).
2. En el destino: `AGENTS.md` mínimo (stack, comandos de build/test, 3–5 restricciones críticas, índice). Empieza vacío; crece por errores reales.
3. Ajusta `harness.toml` (`[verify]` con los comandos de lint/test del proyecto) y `skills.toml`.
4. Una skill del área que más se toca y 3–4 entidades en `docs/knowledge/`.
5. `harness audit` y `./scripts/init.sh` deben pasar.

## Advertencia: el workspace abierto

El editor carga el hook del **workspace abierto**. Si abres una carpeta padre, el hook del repo hijo no es el que corre; si su ruta no existe, un hook fail-closed corta todo el shell. Abre el editor en la raíz del repo que tiene `.harness/`.

## Qué NO copiar

Reglas, skills o knowledge de otro proyecto: meten contradicciones y ruido que este repo no necesita.
