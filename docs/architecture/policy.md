# Política, hooks y HITL

## Una sola implementación

`backend/src/harness/policy/engine.py` (stdlib) lee `.harness/policy.toml`. La usan:

- los **hooks** de `.harness/hooks/` (Claude Code vía `.claude/settings.json`, Cursor vía `beforeShellExecution`/`preToolUse`);
- el **bucle propio** (`loop/loop.py`) antes de cada herramienta.

## Decisiones

`deny` (bloquea, exit 2) · `ask` (pide confirmación humana) · `allow`. Gana lo más restrictivo.

**Fail-closed (ADR 0004):** payload ilegible, comando que no es string, excepción, `policy.toml` ausente o import roto ⇒ `deny`.

## Qué cubre

| Tipo | Ejemplos | Decisión |
|---|---|---|
| Destructivo | borrado recursivo de raíz/home, push forzado, script remoto a un shell, leer `.env` | deny |
| Irreversible / alto impacto | commit, push, borrar archivos, instalar dependencias, deploy, red externa, `git reset --hard` | ask |
| Autoprotección | editar `policy.toml`, hooks, `harness.toml`, `policy/`, settings | ask |

Los hooks adicionales: `post_edit.py` (ruff + checklist AI-friendly: archivo ≤ 400 líneas, función ≤ 60) y `on_stop.py` (impide cerrar si lint o tests fallan).

## HITL

En el bucle propio un `ask` crea una solicitud en `.harness/hitl/<id>.json` (estado `pending`) y el modelo recibe «BLOQUEADO (pendiente de aprobación)». Un humano resuelve desde el panel (*Gates & Policy*) o editando el estado; la siguiente ejecución del mismo comando pasa. Un `deny` **nunca** se puede aprobar.

Lista inicial de acciones irreversibles: `policy.toml` → `[irreversible]`.

## Lo que el gate no ve (queda en el sí humano)

Ediciones hechas desde dentro de un proceso Python, escrituras de red desde código, un `shutil.rmtree`. Por eso el principio: lo que no puede fallar se convierte en hook; lo que el hook no ve, en una regla explícita de `AGENTS.md`.
