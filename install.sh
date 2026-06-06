#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
PYTHON="/opt/homebrew/bin/python3.12"
VENV="$SCRIPT_DIR/.venv"

echo "==> Investment Research MCP — installer"
echo ""

# 1. Check Python 3.12
if [[ ! -x "$PYTHON" ]]; then
  echo "ERROR: Python 3.12 not found at $PYTHON"
  echo "Install it with: brew install python@3.12"
  exit 1
fi
echo "[1/4] Python 3.12 found: $("$PYTHON" --version)"

# 2. Create venv if needed
if [[ ! -d "$VENV" ]]; then
  echo "[2/4] Creating virtual environment..."
  "$PYTHON" -m venv "$VENV"
else
  echo "[2/4] Virtual environment already exists, skipping."
fi

# 3. Install dependencies
echo "[3/4] Installing dependencies..."
"$VENV/bin/pip" install --quiet --upgrade pip
"$VENV/bin/pip" install --quiet -r "$SCRIPT_DIR/requirements.txt"
"$VENV/bin/pip" install --quiet mcp

# 4. Register MCP server with Claude Code (local scope = this project only)
echo "[4/4] Registering MCP server with Claude Code (local scope)..."
claude mcp add --scope local investment-research \
  -- "$VENV/bin/python" "$SCRIPT_DIR/mcp_server.py"

echo ""
echo "Done! The investment-research MCP server is registered for this project only."
echo ""
echo "Verify with:  claude mcp list"
echo "Remove with:  claude mcp remove investment-research --scope local"
echo ""
echo "Start a new Claude Code session here and ask:"
echo '  "Research VWCE.DE — performance, tax impact at €110 cost basis, 200 shares,"'
echo '  "and house projection for a €500K target with €2K/month contributions."'
