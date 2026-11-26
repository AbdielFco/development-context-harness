# Memoria

## Cuatro capas (embudo: mucho abajo, poco arriba)

| Capa | Dónde | Se carga |
|---|---|---|
| 4 Inyectado | `AGENTS.md` + `.harness/memory/index.md` | Cada sesión |
| 3 Wiki | `.harness/memory/wiki/*.md` | Bajo demanda (índice → `grep`/BM25) |
| 2 Working | `.harness/memory/working/{progress.md,notes.md,artifacts/}` | `progress.md` en el bloque 3 |
| 1 Transcripts | `.harness/memory/transcripts/*.jsonl` | **Nunca en vivo**; solo dreaming |

Además, la memoria de **tarea** del flujo humano: `docs/work/<TICKET>.md` (se borra al cerrar), decisiones en `docs/decisions/` y hechos en `docs/knowledge/`.

## `progress.md` (contrato)

Frontmatter obligatorio: `task`, `phase` (`plan|implement|verify|done`), `size` (`small|medium|large`), `session`, `updated` (ISO-8601). Secciones obligatorias: Objective, Approved plan, Done, Remaining, Decisions, Findings, Gate reports, Next session. Se valida al escribir y en `init.sh`. Único escritor: la sesión principal.

Reinicio por subtarea: cada ítem corre en una ventana limpia (`loop/subtasks.py`); al cerrar se mueve de *Remaining* a *Done*, sube `session` y se fija *Next session*.

## Truncado

Salida > `max_lines` o `max_bytes` → archivo completo en `working/artifacts/output_<id>.txt`; en contexto: `head_lines` + `tail_lines` + líneas con `error|traceback|exception|fail` + ruta + `[exit_code=N]`. Nunca se pierde el exit code ni un traceback (test de propiedad).

## Transcripts

JSONL por sesión, **git-ignorado**, con redacción de secretos al escribir (tokens, claves, `Bearer`, variables `*_KEY|*_TOKEN|*_SECRET|*_PASSWORD`) y retención de `transcript_retention_days` (`harness prune`).

## Compactación

Solo modo conversacional. Poda salidas de herramientas viejas, resume el resto y **re-adjunta decisiones y estado literales** aunque el resumen sea malo. En ejecución autónoma no se compacta: se reinicia y se lee de disco.

## Dreaming

Offline, lee 1–100 transcripts + wiki y escribe una **propuesta** en `memory/proposals/<id>/` (`wiki/` + `changes.md`). Reglas: promover con ≥ `promote_min_sessions` sesiones y sin contradicción; borrar lo contradicho; fusionar duplicados; tope `max_wiki_notes`. Aplicar exige **evals sin regresión y aprobación humana** (`harness dream --approve <id>` y luego `--apply <id>`); deja respaldo en `previous/`.

Las notas que alimentan dreaming son eventos `{"kind": "note", "key": ..., "text": ..., "contradicts": [...]}` en los transcripts.
