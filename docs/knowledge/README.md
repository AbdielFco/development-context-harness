# Knowledge — hechos permanentes del proyecto

Qué es verdad en este dominio y de dónde sale. Se indexa con BM25 (`harness index "<consulta>"`).

```text
docs/knowledge/
├── concepts/<slug>.md      # un concepto del harness por archivo
└── glossary.md
```

Reglas: un hecho por bloque (párrafos separados por línea en blanco = un chunk), encabezado propio, sin copiar lo que ya dice el código. Los nombres de archivo en inglés; el contenido en español. Se actualiza cuando un *context gap* nombra `knowledge`.
