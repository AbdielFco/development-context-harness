#!/usr/bin/env python3
"""PostToolUse tras editar: formatea/lintea el archivo tocado y vigila el checklist AI-friendly (hueco 12).

No bloquea la edición: devuelve exit 2 con el motivo para que el agente lo corrija en el siguiente paso.
"""

import json
import subprocess
import sys

import _bootstrap

MAX_FILE_LINES = 400
MAX_FUNC_LINES = 60


def _file(payload: dict) -> str | None:
    inp = payload.get("tool_input", {})
    return inp.get("file_path") or inp.get("path")


def _long_functions(text: str) -> list[str]:
    import ast

    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return [f"SyntaxError: {exc}"]
    out = []
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.end_lineno:
            size = n.end_lineno - n.lineno + 1
            if size > MAX_FUNC_LINES:
                out.append(f"{n.name}: {size} líneas (> {MAX_FUNC_LINES})")
    return out


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError:
        return 0
    path = _file(payload)
    if not path or not path.endswith(".py"):
        return 0
    f = _bootstrap.ROOT / path if not path.startswith("/") else __import__("pathlib").Path(path)
    if not f.is_file():
        return 0
    problems = []
    text = f.read_text(encoding="utf-8")
    if len(text.splitlines()) > MAX_FILE_LINES:
        problems.append(f"archivo > {MAX_FILE_LINES} líneas: divide el módulo")
    problems += _long_functions(text)
    r = subprocess.run(["ruff", "check", str(f)], capture_output=True, text=True, check=False)
    if r.returncode not in (0, 127) and r.stdout.strip():
        problems.append(r.stdout.strip()[:800])
    if problems:
        print("post_edit: " + " | ".join(problems), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
