---
scope: ["**/*{auth,secret,policy,hooks}*", ".harness/hooks/**"]
---
# Reglas de seguridad

- Fail-closed: payload ilegible, excepción o regla ausente ⇒ `deny`.
- Los hooks son stdlib y no escriben fuera de stdout/stderr.
- Nunca imprimir valores de variables de entorno; solo nombres.
