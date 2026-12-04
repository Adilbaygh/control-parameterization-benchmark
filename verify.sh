#!/usr/bin/env bash
# Check this package against the result files it ships with.
# Recomputes nothing; takes about a minute.  Returns 0 if every step passes.
set -u

cd "$(dirname "$0")"
export PYTHONIOENCODING=utf-8
export PYTHONUTF8=1

PY="${PYTHON:-python3}"
if [ -x .venv/bin/python ]; then PY=.venv/bin/python; fi
if ! "$PY" -c "import sys" >/dev/null 2>&1; then
    echo "Python did not run: $PY"
    echo "Create the environment first:"
    echo "    python3 -m venv .venv"
    echo "    . .venv/bin/activate"
    echo "    python -m pip install -r code/requirements.txt"
    exit 2
fi

echo
echo "Verifying the package   $(date '+%Y-%m-%d %H:%M')"
echo "Python : $PY"

fails=0
summary=""

step() {
    name="$1"; shift
    echo
    printf -- '-%.0s' {1..74}; echo
    echo "  $name"
    printf -- '-%.0s' {1..74}; echo
    start=$(date +%s)
    "$@"
    rc=$?
    end=$(date +%s)
    if [ $rc -eq 0 ]; then
        echo "  -> PASS"
        summary="${summary}  PASS  $name  ($((end-start))s)\n"
    else
        echo "  -> FAIL (exit $rc)"
        summary="${summary}  FAIL  $name  ($((end-start))s)\n"
        fails=$((fails+1))
    fi
}

step "1/5  environment"                        "$PY" -X utf8 -B code/check_environment.py
step "2/5  18 unit tests"                      bash -c "cd code && '$PY' -X utf8 -B -m pytest -q"
step "3/5  27 equations against the code"      "$PY" -X utf8 -B code/check_formulas.py
step "4/5  35 quoted numbers against results/" "$PY" -X utf8 -B code/check_manuscript_numbers.py
step "5/5  tables rebuilt from results/"       "$PY" -X utf8 -B code/check_tables_unchanged.py

echo
printf '=%.0s' {1..74}; echo
printf "$summary"
echo
if [ $fails -gt 0 ]; then
    echo "$fails step(s) failed; see the messages above."
    exit 1
fi
echo "All checks passed: the code, the results and the published numbers agree."
