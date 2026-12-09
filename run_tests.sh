#!/usr/bin/env bash
# run_tests.sh — Quick test runner for agent-os
# Usage: ./run_tests.sh [extra pytest args]

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_ROOT"

echo "=== agent-os test suite ==="
echo "Python: $(python3 --version)"

# Ensure test dependencies are available
if ! python3 -c "import pytest" 2>/dev/null; then
    echo "[!] pytest not found — installing..."
    pip install pytest --quiet
fi

# Run tests
python3 -m pytest tests/ "$@" -q --tb=short
