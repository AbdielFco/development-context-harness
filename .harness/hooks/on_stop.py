#!/usr/bin/env python3
"""Stop: impide cerrar la sesión si lint o tests fallan (verificación determinista, no obediencia)."""

import json
import os
import subprocess
import sys

import _bootstrap


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError:
        payload = {}
    if payload.get("stop_hook_active"):      # evita bucles infinitos de Stop
        return 0
    r = subprocess.run(
        ["uv", "run", "--project", "backend", "harness", "stop-gate"],
        cwd=_bootstrap.ROOT, capture_output=True, text=True, check=False,
        env={**os.environ, "HARNESS_ROOT": str(_bootstrap.ROOT)},
    )
    if r.returncode != 0:
        print("on_stop: lint/tests fallan; no se cierra.\n" + (r.stdout + r.stderr)[-1500:], file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
