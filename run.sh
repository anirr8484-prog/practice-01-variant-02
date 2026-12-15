#!/bin/sh
set -eu
cd "$(dirname "$0")"
python_bin="${PYTHON:-python3}"
case "${1:-repl}" in
  repl|server|demo) exec "$python_bin" -m "src.${1:-repl}" ;;
  test)
    "$python_bin" -m coverage run --branch --source=src -m pytest -q
    exec "$python_bin" -m coverage report -m
    ;;
  *) echo "Use: ./run.sh [repl|server|demo|test]" >&2; exit 2 ;;
esac
