---
name: add-layer-module
description: Añadir o modificar un módulo de las seis capas del runtime (ingest, assembler, memory, loop, verify, observe).
---
# Añadir un módulo de capa

1. Identifica la capa (`docs/architecture/layers.md`) y el paquete en `backend/src/harness/<capa>/`.
2. Escribe primero el test en `backend/tests/unit/` (debe fallar).
3. Implementa el cambio mínimo. Datos con dataclasses; sin `print`.
4. Si cambia el orden del ensamblado o lo cacheable, actualiza el test golden en `tests/golden/`.
5. `make lint test audit`. Si el núcleo creció, `make audit` indica qué mover a `skills/` o `rules/`.
6. Añade un caso en `.harness/evals/datasets/` si el cambio afecta comportamiento medible.
