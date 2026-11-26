#!/usr/bin/env python3
"""PreToolUse / beforeShellExecution. Lee el payload por stdin; deny → exit 2 (fail-closed).

Cualquier fallo (política ausente, import roto, payload ilegible) BLOQUEA. Nunca se ejecuta en silencio.
"""

import sys

try:
    import _bootstrap  # noqa: F401
    from harness.policy.engine import main_hook

    code, out = main_hook(_bootstrap.ROOT / ".harness" / "policy.toml", sys.stdin.read())
except Exception as exc:  # noqa: BLE001
    code, out = 2, f'{{"permission":"deny","user_message":"gate roto: {exc!s}"}}'
print(out)
sys.exit(code)
