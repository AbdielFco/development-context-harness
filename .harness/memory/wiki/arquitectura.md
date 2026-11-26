# Arquitectura del harness

El modelo es el motor; el harness decide qué entra al contexto, qué puede ejecutar, cómo persiste
estado y cómo se verifica. `.harness/` son datos (Markdown/TOML); `backend/src/harness/` es el código
que los lee y escribe. Los hooks de `.harness/hooks/` solo delegan en `harness.policy`.

El ensamblador ordena por estabilidad: estático (cacheable) → reglas/spec → progress → turno.
La compactación solo se usa en modo conversacional; en ejecución autónoma se reinicia y se lee de disco.
