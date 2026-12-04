#!/usr/bin/env bash
# Recompute everything from scratch and compare with the published results.
# Takes 20-30 minutes.
#
# The repository is left exactly as it was: the new run is put in rerun/ and
# the published results/ and figures/ are restored, so verify.sh keeps
# checking the run the paper reports.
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
    echo "Your repository is left unchanged; the new run goes into rerun/."
    printf 'Continue? (y/yes) '
    read -r answer
    case "$answer" in
        y|Y|yes|YES) ;;
        *) echo "Cancelled."; exit 0 ;;
    esac
fi

rm -rf rerun .rerun_published
mkdir -p .rerun_published
cp -r results .rerun_published/results
cp -r figures .rerun_published/figures

restore() {
    rm -rf results figures
    mv .rerun_published/results results
    mv .rerun_published/figures figures
    rmdir .rerun_published 2>/dev/null || true
}

echo
printf -- '-%.0s' {1..74}; echo
echo "  1/4  run_experiments.py   (self-tests, then every experiment)"
printf -- '-%.0s' {1..74}; echo
start=$(date +%s)
if ! ( cd code && "$PY" -X utf8 -B run_experiments.py ); then
    echo "  run_experiments.py failed."
    restore
    exit 1
fi
echo "  $(( ($(date +%s)-start)/60 )) minutes"

echo
printf -- '-%.0s' {1..74}; echo
echo "  2/4  make_figures.py"
printf -- '-%.0s' {1..74}; echo
if ! ( cd code && "$PY" -X utf8 -B make_figures.py ); then
    echo "  make_figures.py failed."
    restore
    exit 1
fi

mkdir -p rerun
mv results rerun/results
mv figures rerun/figures
restore

echo
printf -- '-%.0s' {1..74}; echo
echo "  3/4  diff_results.py   (published run vs this run)"
printf -- '-%.0s' {1..74}; echo
"$PY" -X utf8 -B code/diff_results.py results rerun/results
diff_rc=$?

echo
printf -- '-%.0s' {1..74}; echo
echo "  4/4  verify.sh   (the package against the published results)"
printf -- '-%.0s' {1..74}; echo
bash verify.sh
verify_rc=$?

echo
printf '=%.0s' {1..74}; echo
echo "The new run is in rerun/; results/ and figures/ are the published ones."
if [ $diff_rc -eq 0 ] && [ $verify_rc -eq 0 ]; then
    echo "Reproduced: nothing the paper relies on moved on this machine."
    exit 0
fi
[ $diff_rc -ne 0 ] && cat <<'MSG'

Some values moved; the list is above. Wall-clock columns always differ, and
on another machine the trajectory-error norms and the iteration counts move
by percent - the paper does not quote them to that precision. Anything else
we would like to hear about: please open an issue with the output of
code/check_environment.py.
MSG
[ $verify_rc -ne 0 ] && echo "A check failed; see the messages above."
exit 1
