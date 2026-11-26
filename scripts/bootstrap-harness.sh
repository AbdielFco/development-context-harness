#!/usr/bin/env bash
# Copia los INVARIANTES del harness a otro repo. Las capas de proyecto (AGENTS.md, rules, skills,
# docs/knowledge) NO se copian: nacen vacías y crecen por context gaps reales.
set -euo pipefail
DEST="${1:?uso: bootstrap-harness.sh <repo-destino>}"
SRC="$(cd "$(dirname "$0")/.." && pwd)"
[ -d "$DEST" ] || { echo "no existe $DEST"; exit 1; }
mkdir -p "$DEST/.harness"/{hooks,agents,rules,skills,specs/{templates,active,archive},memory/{wiki,working,transcripts,proposals},evals/{datasets,reports}} "$DEST/docs"/{work,decisions,knowledge} "$DEST/.claude"
cp "$SRC"/.harness/hooks/*.py "$DEST/.harness/hooks/"
cp "$SRC"/.harness/agents/*.md "$DEST/.harness/agents/"
cp "$SRC"/.harness/specs/templates/*.md "$DEST/.harness/specs/templates/"
cp "$SRC"/.harness/policy.toml "$DEST/.harness/"
cp "$SRC"/.claude/settings.json "$DEST/.claude/settings.json"
cp "$SRC"/docs/work/0000-template.md "$DEST/docs/work/"
[ -f "$DEST/harness.toml" ] || cp "$SRC/harness.toml" "$DEST/harness.toml"
mkdir -p "$DEST/backend/src" && cp -r "$SRC/backend/src/harness" "$DEST/backend/src/"
[ -f "$DEST/backend/pyproject.toml" ] || cp "$SRC/backend/pyproject.toml" "$DEST/backend/"
cat <<MSG
Invariantes copiados a $DEST.
Siguiente (ver docs/adopt.md): escribir un AGENTS.md mínimo, una skill del área más tocada y 3–4
entidades de knowledge. Abre el editor en la raíz de ESTE repo: el hook del workspace abierto es el que corre.
MSG
