---
name: write-eval-case
description: Escribir un caso de evaluación JSONL para la suite EDD antes de cambiar un prompt, regla o herramienta.
---
# Escribir un caso de eval

Un caso por línea en `.harness/evals/datasets/<tema>.jsonl`. Tipos soportados (`kind`):

| kind | campos |
|---|---|
| `policy` | `command` (o `payload`), `expect` = allow\|ask\|deny |
| `spec_lint` | `text`, `expect_ok` |
| `route` | `paths`, `changed_lines`, `expect_lane` |
| `truncate` | `n` o `lines`, `exit_code`, `must_contain` |
| `progress` | `text`, `expect_valid` |
| `assembly` | `task`, `paths`, `expect_included`, `expect_excluded` |
| `wiki` | `query`, `expect_path_contains` |
| `loop` | `task`, `script` (respuestas del FakeProvider), `expect_blocked`, `expect_text` |

Usa casos reales: un bug histórico o un error repetido. Tras añadirlos: `make evals`; si es una mejora
legítima, `harness evals --update-baseline`.
