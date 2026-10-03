#!/bin/zsh
set -euo pipefail
cd "${0:A:h}"
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else "Python 3.10 or newer is required.")'
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
./build.sh
print 'Better Siri is ready. Configure your local MCP client to run start-mcp.sh.'
