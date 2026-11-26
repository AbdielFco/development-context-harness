---
scope: [backend/**/*.py]
---
# Reglas del backend Python

- Un módulo por capa del harness (`ingest`, `assembler`, `memory`, `loop`, `verify`, `observe`).
- Tipado completo; dataclasses para datos; sin estado global salvo `tokens.set_counter`.
- Errores con excepciones propias; nada de `except:` desnudo ni `print` (solo `cli.py`).
- `policy/` es stdlib pura: los hooks la cargan sin el venv.
- Todo cambio de comportamiento lleva un test que falla antes (`backend/tests/`).
