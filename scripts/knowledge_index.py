#!/usr/bin/env python3
"""Atajo stdlib-free: delega en `harness index` (BM25 en memoria, ADR 0003)."""

import os
import sys

os.execvp("uv", ["uv", "run", "--project", "backend", "harness", "index", *sys.argv[1:]])
