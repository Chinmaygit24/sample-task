#!/usr/bin/env bash
# Oracle solution: applies the reference fix to environment/game_api.py and
# environment/reconcile.py, then runs the test suite to confirm everything passes.
set -euo pipefail
cd "$(dirname "$0")/.."

cp solution/game_api_fixed.py environment/game_api.py
cp solution/reconcile_solution.py environment/reconcile.py

bash tests/test.sh
