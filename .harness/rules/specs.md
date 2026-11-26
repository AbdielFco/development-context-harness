---
scope: [.harness/specs/**]
---
# Reglas de specs

- Chico: `light-plan.md`. Mediano/grande: `full-spec.md` con aprobación humana antes de escribir código.
- Cada criterio: `- GIVEN … WHEN … THEN … verify: `comando` → valor esperado`.
- Sin "funciona correctamente", sin criterios que solo comprueben existencia, sin verificación solo por judge.
- Al hacer merge la spec pasa a `specs/archive/`; el contrato que sobreviva se promueve a `docs/knowledge/`.
