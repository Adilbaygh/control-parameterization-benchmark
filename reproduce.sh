#!/usr/bin/env bash
# Recompute everything from scratch and compare with the published results.
# Takes 20-30 minutes.  Only the wall-clock columns are expected to differ.
set -u

cd "$(dirname "$0")"
export PYTHONIOENCODING=utf-8
export PYTHONUTF8=1

PY="${PYTHON:-python3}"
if [ -x .venv/bin/python ]; then PY=.venv/bin/python; fi
if ! "$PY" -c "import sys" >/dev/null 2>&1; then
    echo "Python did not run: $PY"
    echo "    python3 -m venv .venv && . .venv/bin/activate"
    echo "    python -m pip install -r code/requirements.txt"
    exit 2
fi

if [ "${1:-}" != "-y" ]; then
    echo
    echo "This recomputes every result in the package (20-30 minutes)."
    echo "The published files are copied to results_as_published/ first."
    printf 'Continue? (y/yes) '
    read -r answer
    case "$answer" in
        y|Y|yes|YES) ;;
        *) echo "Cancelled."; exit 0 ;;
    esac
fi

published=results_as_published
rm -rf "$published"
mkdir -p "$published"
find results -maxdepth 1 -type f -exec cp {} "$published"/ \;
echo
echo "Published results kept in $published"

echo
printf -- '-%.0s' {1..74}; echo
echo "  1/4  run_experiments.py   (self-tests, then every experiment)"
printf -- '-%.0s' {1..74}; echo
start=$(date +%s)
( cd code && "$PY" -X utf8 -B run_experiments.py ) || {
    echo "  run_experiments.py failed; results/ was not changed."; exit 1; }
echo "  $(( ($(date +%s)-start)/60 )) minutes"

echo
printf -- '-%.0s' {1..74}; echo
echo "  2/4  make_figures.py"
printf -- '-%.0s' {1..74}; echo
( cd code && "$PY" -X utf8 -B make_figures.py ) || { echo "  make_figures.py failed."; exit 1; }

echo
printf -- '-%.0s' {1..74}; echo
echo "  3/4  diff_results.py   (published run vs this run)"
printf -- '-%.0s' {1..74}; echo
"$PY" -X utf8 -B code/diff_results.py "$published" results
diff_rc=$?

echo
printf -- '-%.0s' {1..74}; echo
echo "  4/4  verify.sh"
printf -- '-%.0s' {1..74}; echo
bash verify.sh
verify_rc=$?

echo
printf '=%.0s' {1..74}; echo
if [ $diff_rc -eq 0 ] && [ $verify_rc -eq 0 ]; then
    echo "Reproduced: this machine gives the published numbers."
    echo "You can delete $published"
    exit 0
fi
[ $diff_rc -ne 0 ] && cat <<'MSG'
Some values moved; the list is above.
Wall-clock columns are expected to move. Anything else is not, and we would
like to hear about it - please open an issue with the output of
code/check_environment.py.
MSG
[ $verify_rc -ne 0 ] && echo "A check failed; see the messages above."
echo "The published results are still in $published"
exit 1
