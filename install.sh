#!/usr/bin/env bash
# Agentix (agx) — Linux & macOS Installer (npm-first, Organized Layout)
# Usage: curl -fsSL https://raw.githubusercontent.com/coderemon24/agentix/main/install.sh | bash

set -e

echo "======================================================================"
echo "  Installing Agentix (agx) in: $(pwd)"
echo "======================================================================"

if command -v npm >/dev/null 2>&1; then
  echo "--> Installing Agentix CLI globally via npm..."
  if npm install -g git+https://github.com/coderemon24/agentix.git; then
    echo "--> Initializing organized workspace (.agentix/, .agents/, worktrees)..."
    agx init --clean
    echo "======================================================================"
    echo "  [SUCCESS] Agentix (agx) installed cleanly via npm!"
    echo "  Run 'agx st' to check team status."
    echo "======================================================================"
    exit 0
  fi
  echo "--> npm install failed, falling back to organized archive install..."
fi

ZIP_URL="https://github.com/coderemon24/agentix/archive/refs/heads/main.tar.gz"
TEMP_DIR=$(mktemp -d)

echo "--> Downloading Agentix bundle from GitHub..."
curl -fsSL "$ZIP_URL" | tar -xz -C "$TEMP_DIR"

SOURCE_DIR="$TEMP_DIR/agentix-main"

# Copy organized directories
mkdir -p .agents .agentix/docs .agentix/scripts .agentix/visual-qa .claude .cursor/rules .windsurf/rules .github
cp -R "$SOURCE_DIR/.agents/"* .agents/
cp -R "$SOURCE_DIR/scripts/"* .agentix/scripts/
cp -R "$SOURCE_DIR/tests/visual-qa/"* .agentix/visual-qa/

for doc in DOCUMENTATION.md CONVENTIONS.md UI-Mandatory.md ui-refactor.md gitcommit.md; do
  [ -f "$SOURCE_DIR/$doc" ] && cp "$SOURCE_DIR/$doc" ".agentix/docs/$doc"
done

[ -f "$SOURCE_DIR/CLAUDE.md" ] && cp "$SOURCE_DIR/CLAUDE.md" ".claude/CLAUDE.md"
[ -f "$SOURCE_DIR/.cursor/rules/agentix.mdc" ] && cp "$SOURCE_DIR/.cursor/rules/agentix.mdc" ".cursor/rules/agentix.mdc"
[ -f "$SOURCE_DIR/.windsurfrules" ] && cp "$SOURCE_DIR/.windsurfrules" ".windsurf/rules/agentix.md"
[ -f "$SOURCE_DIR/.github/copilot-instructions.md" ] && cp "$SOURCE_DIR/.github/copilot-instructions.md" ".github/copilot-instructions.md"
[ -f "$SOURCE_DIR/AGENTS.md" ] && cp "$SOURCE_DIR/AGENTS.md" "AGENTS.md"

chmod +x .agentix/scripts/agx.py

rm -rf "$TEMP_DIR"

echo "--> Initializing Git branches and worktrees..."
python3 .agentix/scripts/agx.py init || python .agentix/scripts/agx.py init

echo "======================================================================"
echo "  [SUCCESS] Agentix (agx) installed in organized .agentix/ layout!"
echo "======================================================================"
