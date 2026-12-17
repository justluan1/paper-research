#!/usr/bin/env bash
# One-line installer for paper-research (macOS / Linux)
# Usage: curl -sSL https://raw.githubusercontent.com/justluan1/paper-research/main/install.sh | bash

set -euo pipefail

REPO_URL="https://github.com/justluan1/paper-research.git"
SKILLS_DIR="$HOME/.gemini/config/skills"
TARGET_DIR="$SKILLS_DIR/paper-research"

echo "==> Installing paper-research skill for Antigravity..."

if ! command -v git >/dev/null 2>&1; then
  echo "Error: git is required but was not found in PATH. Please install git and try again." >&2
  exit 1
fi

if ! command -v python3 >/dev/null 2>&1 && ! command -v python >/dev/null 2>&1; then
  echo "Warning: Python 3 was not found in PATH. paper-research scripts require Python 3.9+ (stdlib only) to run." >&2
fi

mkdir -p "$SKILLS_DIR"

if [ -L "$TARGET_DIR" ] || [ -e "$TARGET_DIR" ]; then
  echo "==> Removing previous installation at $TARGET_DIR..."
  rm -rf "$TARGET_DIR"
fi

echo "==> Cloning $REPO_URL -> $TARGET_DIR..."
git clone --depth 1 "$REPO_URL" "$TARGET_DIR"

echo ""
echo "Successfully installed paper-research to: $TARGET_DIR"
echo "Next step: Restart Antigravity, then invoke /paper-research in any project."
