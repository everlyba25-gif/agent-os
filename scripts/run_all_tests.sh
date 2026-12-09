#!/usr/bin/env bash
# ==============================================================================
# Agent-OS Unified Test Runner & Verification Pipeline
# Runs Backend (Pytest) and Frontend (Vitest) suites with exit code propagation.
# ==============================================================================

set -eo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

# ANSI Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m' # No Color

RUN_BACKEND=true
RUN_FRONTEND=true
FAST_MODE=false

for arg in "$@"; do
    case $arg in
        --backend-only)
            RUN_FRONTEND=false
            ;;
        --frontend-only)
            RUN_BACKEND=false
            ;;
        --fast|-q)
            FAST_MODE=true
            ;;
        --help|-h)
            echo "Usage: ./scripts/run_all_tests.sh [OPTIONS]"
            echo "Options:"
            echo "  --backend-only   Run only backend pytest suite"
            echo "  --frontend-only  Run only frontend vitest suite"
            echo "  --fast, -q       Run backend without slow stress tests"
            echo "  --help, -h       Display this help message"
            exit 0
            ;;
    esac
done

echo -e "${BOLD}${CYAN}====================================================${NC}"
echo -e "${BOLD}${CYAN}      Agent-OS Automated CI/CD Test Pipeline       ${NC}"
echo -e "${BOLD}${CYAN}====================================================${NC}"
START_TIME=$(date +%s)
FAILED=0

# --- 1. Backend Pytest Suite ---
if [ "$RUN_BACKEND" = true ]; then
    echo -e "\n${BOLD}${YELLOW}[1/2] Running Backend Pytest Suite...${NC}"
    cd "$ROOT_DIR"
    
    PYTEST_BIN="$ROOT_DIR/venv/bin/pytest"
    if [ ! -x "$PYTEST_BIN" ]; then
        PYTEST_BIN="pytest"
    fi

    PYTEST_ARGS="tests/ -q"
    if [ "$FAST_MODE" = true ]; then
        PYTEST_ARGS="tests/ --ignore=tests/test_sqlite_concurrency_stress.py -q"
    fi

    if $PYTEST_BIN $PYTEST_ARGS; then
        echo -e "${GREEN}✓ Backend pytest suite passed!${NC}"
    else
        echo -e "${RED}✗ Backend pytest suite failed!${NC}"
        FAILED=1
    fi
fi

# --- 2. Frontend Vitest Suite ---
if [ "$RUN_FRONTEND" = true ]; then
    echo -e "\n${BOLD}${YELLOW}[2/2] Running Frontend Vitest Suite...${NC}"
    cd "$ROOT_DIR/web"
    
    if npm test; then
        echo -e "${GREEN}✓ Frontend Vitest suite passed!${NC}"
    else
        echo -e "${RED}✗ Frontend Vitest suite failed!${NC}"
        FAILED=1
    fi
fi

END_TIME=$(date +%s)
ELAPSED=$((END_TIME - START_TIME))

echo -e "\n${BOLD}${CYAN}====================================================${NC}"
if [ $FAILED -eq 0 ]; then
    echo -e "${BOLD}${GREEN}  ALL TEST SUITES PASSED SUCCESSFULLY (${ELAPSED}s)  ${NC}"
    echo -e "${BOLD}${CYAN}====================================================${NC}"
    exit 0
else
    echo -e "${BOLD}${RED}  SOME TESTS FAILED (${ELAPSED}s)                     ${NC}"
    echo -e "${BOLD}${CYAN}====================================================${NC}"
    exit 1
fi
