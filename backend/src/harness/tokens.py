"""Contador de tokens enchufable. Por defecto una aproximación (≈4 caracteres/token)."""

from __future__ import annotations

import math
from collections.abc import Callable

TokenCounter = Callable[[str], int]


def approx_tokens(text: str) -> int:
    return math.ceil(len(text) / 4) if text else 0


_counter: TokenCounter = approx_tokens


def set_counter(counter: TokenCounter) -> None:
    global _counter
    _counter = counter


def count(text: str) -> int:
    return _counter(text)
