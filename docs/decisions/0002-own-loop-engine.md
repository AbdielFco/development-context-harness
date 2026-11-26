# 0002 — Motor: bucle propio sobre el SDK

- **Fecha:** 2026-11-26 · **Estado:** aceptada
- **Contexto:** hueco 6 — no estaba elegido qué proceso ejecuta `.harness/`.
- **Decisión:** bucle propio de ~150 líneas (`loop/loop.py`) con adaptador de proveedor y `FakeProvider` determinista. Claude Code y Cursor consumen `.harness/` mediante hooks.
- **Alternativas rechazadas:** LangGraph/Temporal por defecto (ver criterio de corte en el plan §9); frameworks que ocultan el prompt final.
- **Cuándo revisitar:** si un flujo cumple algún criterio de corte del plan §9.
