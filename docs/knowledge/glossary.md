# Glosario

## Context harness
Infraestructura que envuelve a un modelo y decide qué entra a la ventana, qué herramientas ejecuta, cómo persiste estado y cómo se verifica su salida. El modelo es el motor; el harness es el chasis, los frenos y el tablero.

## Context gap
Capa que faltó para que un agente acertara: `agents_md` (comando o permiso), `skill` (cómo se escribe o prueba este código) o `knowledge` (qué significa un dato). Se paga una vez, en disco.

## Capa siempre-inyectada
`AGENTS.md` + `memory/index.md` + catálogo de skills + definiciones de herramientas. Se audita contra `always_on_max_ratio`.

## Spec lint
Rechazo automático de criterios de aceptación débiles: sin comando de verificación, sin valor esperado, solo existencia, lenguaje vago o verificables solo por judge.

## HITL
Parada humana: al aprobar spec o plan y en acciones irreversibles; nunca en cada paso intermedio.

## Dreaming
Consolidación offline de memoria: propone una wiki nueva a partir de transcripts; no muta la viva y exige evals sin regresión más aprobación humana.

## pass^k
Fracción de casos que pasan las k repeticiones; mide estabilidad, no solo acierto.
