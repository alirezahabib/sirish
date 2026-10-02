#!/bin/zsh
set -euo pipefail
cd "${0:A:h}"
if [[ ! -x .venv/bin/python ]]; then
    print -u2 'Run setup-plugin.sh first to build the helper and install the MCP runtime.'
    exit 1
fi
exec .venv/bin/python server.py
