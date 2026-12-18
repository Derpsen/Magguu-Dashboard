#!/bin/sh
# Local gate used by .githooks/pre-push. Covers the CI jobs that otherwise
# only fail after the push: installer (validate.yml updater) and drift-check
# (quality.yml), plus the checks the hook already ran.
set -eu
cd "$(git rev-parse --show-toplevel)"
rl() { sh tools/run-limited.sh "$@"; }
PY=$(command -v python3 || command -v python)
echo "[check] docs drift"; rl 60 bash tools/docs-drift.sh; rl 60 python3 tools/docs-sync.py
echo "[check] drift-check"; rl 60 bash tools/drift-check.sh
echo "[check] unittest"; rl 900 "$PY" -m unittest discover -s tests
echo "[check] validate.py"; rl 120 "$PY" validate.py
echo "[check] install"; rl 180 sh tests/test-install.sh
if command -v actionlint >/dev/null 2>&1; then
  echo "[check] actionlint"; rl 120 actionlint .github/workflows/*.yml
else echo "[check] WARNING: actionlint not installed, skipping" >&2; fi
if command -v shellcheck >/dev/null 2>&1; then
  files=$(git ls-files '*.sh' '.githooks/*')
  if [ -n "$files" ]; then echo "[check] shellcheck"; echo "$files" | xargs sh tools/run-limited.sh 120 shellcheck; fi
else echo "[check] WARNING: shellcheck not installed, skipping" >&2; fi
echo "[check] all checks passed"
