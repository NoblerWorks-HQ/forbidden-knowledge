#!/usr/bin/env bash
# The test suite, as the pre-push gate runs it (.ci-local.json "tests"):
#   1. pytest over scripts/build_*.py with the coverage floor in pyproject.toml ([tool.coverage.report] fail_under)
#   2. node --test over tests/*.test.mjs (the Code Breaker / ELS search lifted from site/index.html)
# Python deps live in a venv under ~/.cache (never system pip), rebuilt when requirements-test.txt changes.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="${FK_TEST_VENV:-$HOME/.cache/forbidden-knowledge/test-venv}"
REQ="$ROOT/requirements-test.txt"
STAMP="$VENV/.req-sha"
want="$(sha256sum "$REQ" | cut -d' ' -f1)"
if [ ! -x "$VENV/bin/python" ] || [ "$(cat "$STAMP" 2>/dev/null)" != "$want" ]; then
    echo "[test] building $VENV"
    if command -v uv >/dev/null 2>&1; then
        uv venv -q --allow-existing "$VENV"
        VIRTUAL_ENV="$VENV" uv pip install -q -r "$REQ"
    else
        python3 -m venv "$VENV"
        "$VENV/bin/pip" install -q -r "$REQ"
    fi
    echo "$want" > "$STAMP"
fi
cd "$ROOT"
export COVERAGE_FILE="${TMPDIR:-/tmp}/fk-coverage-$$"
trap 'rm -f "$COVERAGE_FILE"' EXIT
"$VENV/bin/python" -m pytest -q --cov --cov-report=term-missing:skip-covered
node --test tests/*.test.mjs
