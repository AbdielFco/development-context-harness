# Errores comunes

Importar `harness.api` desde un hook: el hook debe ser stdlib y cargar solo `harness.policy`.
Meter contenido dinámico (fechas, ids) en el bloque estático: rompe el prompt caching.
Dar por bueno un criterio de aceptación sin comando verificable: `harness` lo rechaza en `spec_lint`.
