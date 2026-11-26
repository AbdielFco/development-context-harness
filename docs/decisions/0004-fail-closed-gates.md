# 0004 — Gates fail-closed

- **Fecha:** 2026-11-26 · **Estado:** aceptada
- **Contexto:** un hook que falla en silencio equivale a no tener hook.
- **Decisión:** payload ilegible, excepción, política ausente o import roto ⇒ `deny` (exit 2). `policy/` es stdlib para funcionar con el venv roto. Resolución: deny > ask > allow. Una sola implementación (`harness.policy`) compartida por hooks y bucle.
- **Alternativas rechazadas:** fail-open (cómodo, pero convierte un bug en una brecha).
- **Cuándo revisitar:** nunca para relajar; solo para ampliar cobertura (ediciones hechas desde procesos Python no se ven).
