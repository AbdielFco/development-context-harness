---
scope: [frontend/**]
---
# Reglas del frontend Alpine.js

- Sin build step ni dependencias salvo `vendor/alpine.min.js` (versión fijada).
- Un componente `x-data` por archivo en `js/components/`; estado compartido solo con `Alpine.store`.
- Todo `fetch` vive en `js/api.js`. Los componentes no conocen URLs.
- El panel es solo lectura salvo HITL y aprobar dreaming.
- Accesible por teclado; tema claro/oscuro con variables CSS.
