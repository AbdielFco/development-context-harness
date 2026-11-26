---
name: write-spec
description: Redactar un light-plan o una full-spec con criterios verificables que pasen el spec lint.
---
# Escribir una spec

- Plantillas en `.harness/specs/templates/`. Copia a `.harness/specs/active/<feat>.md`.
- Criterio válido: `- GIVEN <estado> WHEN <acción> THEN <resultado> verify: `<comando>` → <valor esperado>`.
- Rechazados por `spec_lint`: sin comando, sin valor esperado, solo existencia, lenguaje vago, solo judge.
- Valida con `harness assemble` (la spec activa entra al contexto) y el lint en el panel (Specs & Work).
