#!/usr/bin/env bash
# Check de sesión. Una línea por chequeo: [OK] / [WARN] / [FAIL]. Cualquier [FAIL] sale 1.
set -u
cd "$(dirname "$0")/.."
FAIL=0
ok()   { echo "[OK]   $*"; }
warn() { echo "[WARN] $*"; }
fail() { echo "[FAIL] $*"; FAIL=1; }

echo "== Tooling"
command -v uv >/dev/null && ok "uv instalado" || fail "uv no instalado"
command -v python3 >/dev/null && ok "python3 instalado" || fail "python3 no instalado"
if command -v uv >/dev/null; then
  uv sync --project backend --check >/dev/null 2>&1 && ok "venv coincide con uv.lock" \
    || fail "venv desactualizado: corre 'make setup' (uv sync --project backend)"
fi

echo "== Archivos base"
for f in AGENTS.md CLAUDE.md harness.toml .harness/policy.toml .harness/memory/index.md \
         .harness/skills/skills.toml .harness/hooks/pre_tool.py .harness/hooks/on_stop.py \
         .harness/hooks/post_edit.py .claude/settings.json frontend/index.html frontend/js/api.js \
         docs/README.md docs/work/0000-template.md; do
  [ -e "$f" ] && ok "$f" || fail "falta $f"
done
for a in planner test-writer implementer validator reviewer explorer; do
  [ -f ".harness/agents/$a.md" ] || fail "falta agente $a"
done

echo "== Env"
[ -f .env.example ] && ok ".env.example" || warn "sin .env.example (opcional)"
[ -f .env ] && ok ".env existe (no se lee)" || warn "sin .env (opcional)"

echo "== Presupuesto del núcleo y progreso"
if command -v uv >/dev/null && [ -d backend/.venv ]; then
  uv run --no-sync --project backend harness audit >/tmp/harness-audit.json 2>&1 \
    && ok "capa siempre-inyectada dentro de presupuesto" \
    || { fail "presupuesto excedido:"; grep -A3 problems /tmp/harness-audit.json; }
  uv run --no-sync --project backend harness check-progress || FAIL=1
  echo "== Tests"
  uv run --no-sync --project backend pytest -q backend/tests 2>&1 | tail -3
  [ "${PIPESTATUS[0]}" -eq 0 ] && ok "tests" || fail "tests en rojo"
fi
exit $FAIL
