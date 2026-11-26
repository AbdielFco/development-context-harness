"""Glob con `**` (fnmatch no lo soporta). Rutas siempre relativas y con `/`."""

from __future__ import annotations

import re
from functools import lru_cache


@lru_cache(maxsize=256)
def _compile(pattern: str) -> re.Pattern[str]:
    i, out = 0, ""
    while i < len(pattern):
        c = pattern[i]
        if pattern.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pattern.startswith("**", i):
            out += ".*"
            i += 2
        elif c == "*":
            out += "[^/]*"
            i += 1
        elif c == "?":
            out += "[^/]"
            i += 1
        elif c == "{":
            j = pattern.index("}", i)
            alts = pattern[i + 1 : j].split(",")
            out += "(?:" + "|".join(re.escape(a) for a in alts) + ")"
            i = j + 1
        else:
            out += re.escape(c)
            i += 1
    return re.compile(out + r"\Z")


def match(pattern: str, path: str) -> bool:
    return bool(_compile(pattern).match(path.replace("\\", "/").removeprefix("./")))


def match_any(patterns: list[str], path: str) -> bool:
    return any(match(p, path) for p in patterns)
