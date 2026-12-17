#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ ! -x .venv/bin/python ]; then
  echo 'First run: create a Python 3.12 environment using the README setup steps.'
  exit 1
fi
exec .venv/bin/python -m streamlit run app.py "$@"
