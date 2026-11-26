"""Parser mínimo de frontmatter (clave: valor, listas inline `[a, b]` o `- item`). Sin dependencias."""

from __future__ import annotations


def _split_top(text: str) -> list[str]:
    """Separa por comas fuera de llaves y comillas (los globs usan `{a,b}`)."""
    parts, depth, quote, cur = [], 0, "", ""
    for ch in text:
        if quote:
            quote = "" if ch == quote else quote
        elif ch in "'\"":
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
            continue
        cur += ch
    return [*parts, cur]


def _scalar(value: str):
    value = value.strip()
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        return [v.strip().strip("'\"") for v in _split_top(inner) if v.strip()] if inner else []
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value


def split(text: str) -> tuple[dict, str]:
    """Devuelve (metadatos, cuerpo). Sin frontmatter → ({}, text)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return {}, text
    meta: dict = {}
    key: str | None = None
    for raw in lines[1:end]:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw.lstrip().startswith("- ") and key is not None:
            meta.setdefault(key, [])
            if not isinstance(meta[key], list):
                meta[key] = []
            meta[key].append(raw.lstrip()[2:].strip().strip("'\""))
            continue
        if ":" in raw:
            k, _, v = raw.partition(":")
            key = k.strip()
            meta[key] = _scalar(v) if v.strip() else []
    return meta, "\n".join(lines[end + 1 :]).lstrip("\n")
