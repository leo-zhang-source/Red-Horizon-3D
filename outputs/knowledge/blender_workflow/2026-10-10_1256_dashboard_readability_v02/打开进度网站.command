#!/bin/zsh
set -eu
TASK_DASHBOARD_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
/usr/bin/python3 "$TASK_DASHBOARD_DIR/scripts/dashboard.py" start --open
