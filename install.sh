#!/usr/bin/env bash
# Install or uninstall paper-research for one or more supported IDEs.
# Usage: bash install.sh --ide all [--uninstall]

set -euo pipefail

REPO_URL="https://github.com/justluan1/paper-research.git"
IDE="antigravity"
UNINSTALL=false
while (($#)); do
  case "$1" in
    --ide)
      (($# >= 2)) || { echo "Error: --ide requires a value." >&2; exit 2; }
      IDE="$2"
      shift 2
      ;;
    --uninstall)
      UNINSTALL=true
      shift
      ;;
    -h|--help)
      echo "Usage: install.sh [--ide antigravity|claude|codex|cursor|gemini|all] [--uninstall]"
      exit 0
      ;;
    *)
      echo "Error: unknown option $1" >&2
      exit 2
      ;;
  esac
done

case "$IDE" in
  antigravity) IDE_PATHS=(".gemini/config/skills") ;;
  claude) IDE_PATHS=(".claude/skills") ;;
  codex) IDE_PATHS=(".codex/skills") ;;
  cursor) IDE_PATHS=(".cursor/skills") ;;
  gemini) IDE_PATHS=(".gemini/skills") ;;
  all) IDE_PATHS=(".gemini/config/skills" ".claude/skills" ".codex/skills" ".cursor/skills" ".gemini/skills") ;;
  *) echo "Error: unsupported IDE '$IDE'." >&2; exit 2 ;;
esac

if ! command -v git >/dev/null 2>&1; then
  echo "Error: git is required but was not found in PATH." >&2
  exit 1
fi

for relative in "${IDE_PATHS[@]}"; do
  parent="$HOME/$relative"
  target="$parent/paper-research"
  if [ "$UNINSTALL" = true ]; then
    if [ -L "$target" ]; then
      rm "$target"
    elif [ -d "$target" ]; then
      rm -rf -- "$target"
    fi
    echo "Removed $target"
    continue
  fi
  mkdir -p "$parent"
  if [ -L "$target" ]; then
    rm "$target"
  elif [ -e "$target" ]; then
    rm -rf -- "$target"
  fi
  echo "Installing paper-research -> $target"
  git clone --depth 1 "$REPO_URL" "$target"
done

if [ "$UNINSTALL" = false ]; then
  echo "Done! Restart your IDE/agent (e.g. Antigravity) to load /paper-research."
fi
