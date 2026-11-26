#!/usr/bin/env bash
# Bounded mutation analysis of a frozen attempt (guide Procedure H) in a disposable copy.
# Usage: mutation-attempt.sh ARTIFACT_DIR TEST_DIR TARGET_MODULE [LABEL] [--venv DIR] [--add-tests FILE:DIR] [--out DIR]
#   e.g. mutation-attempt.sh artifacts/pilot/pilot-02 app01/tests/agent/pilot_02 app01/serializers.py
# Mutates TARGET_MODULE only and kills mutants with the tests in TEST_DIR only (the agent tests by default).
# Outputs: ARTIFACT_DIR/evaluation/07-mutation[-LABEL]/ (config, console log, results, survivor diffs).
# Reference mutation check (D43, T6): --add-tests copies a hidden-reference file into backend/DIR of the
# disposable copy, TEST_DIR then names DIR, --venv selects the evaluator environment for Hypothesis, and
# --out writes the records to a private, git-ignored folder, e.g.
#   mutation-attempt.sh artifacts/pilot/pilot-05 reference_properties app01/serializers.py \
#     --venv ~/ngtdd-workspace/evaluator/.venv --add-tests operator/references/pilot-05/test_properties_pilot_05.py:reference_properties \
#     --out operator/references/evaluations/pilot-05/08-mutation-properties
set -euo pipefail
ATT=$(realpath "$1"); AGENT_TESTS=$2; TARGET=$3; shift 3
LABEL=""; if [ $# -gt 0 ] && [ "${1#--}" = "$1" ]; then LABEL="-$1"; shift; fi
VENV=~/ngtdd-workspace/NoteGenius/.venv; ADD=""; OUT="$ATT/evaluation/07-mutation$LABEL"
while [ $# -gt 0 ]; do
  case $1 in
    --venv) VENV=$(realpath "$2"); shift 2 ;;
    --add-tests) ADD=$2; shift 2 ;;
    --out) OUT=$(realpath -m "$2"); shift 2 ;;
    *) echo "unknown option $1"; exit 2 ;;
  esac
done
case $OUT in
  */operator/references/*) git -C "$(dirname "$0")/.." check-ignore -q "$OUT" || { echo "refusing: $OUT is not git-ignored"; exit 1; } ;;
esac
test ! -e "$OUT"; mkdir -p "$OUT"
ADD_DIR=""
if [ -n "$ADD" ]; then ADD_FILE=$(realpath "${ADD%%:*}"); ADD_DIR=${ADD#*:}; fi
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
tar -xf "$ATT/candidate-backend.tar" -C "$TMP"
cd "$TMP/backend"
if [ -n "$ADD_DIR" ]; then mkdir -p "$ADD_DIR"; cp "$ADD_FILE" "$ADD_DIR/"; touch "$ADD_DIR/__init__.py"; fi
cat > pyproject.toml <<EOF
[tool.mutmut]
source_paths = ["app01/"]
only_mutate = ["$TARGET"]
do_not_mutate = ["app01/tests/*", "app01/migrations/*"]
also_copy = ["Test/", "pytest.ini", "conftest.py", "manage.py"${ADD_DIR:+, \"$ADD_DIR/\"}]
pytest_add_cli_args_test_selection = ["$AGENT_TESTS"]
use_git_change_detection = false
EOF
cp pyproject.toml "$OUT/pyproject.toml"
export PATH="$VENV/bin:$PATH"
{
  echo "mutmut $(mutmut --version | awk '{print $NF}'); target $TARGET; tests $AGENT_TESTS"
  [ -z "$ADD_DIR" ] || echo "added tests $(basename "$ADD_FILE") sha256 $(sha256sum "$ADD_FILE" | cut -d' ' -f1); python $VENV"
  echo "target sha256 $(sha256sum "$TARGET" | cut -d' ' -f1)"
  echo "== unmutated run"; python -m pytest "$AGENT_TESTS" -q -p no:cacheprovider -W ignore::FutureWarning | tail -1
} > "$OUT/summary.txt"
start=$(date +%s)
mutmut run > "$OUT/run-console.log" 2>&1 || echo "mutmut run exit $?" >> "$OUT/summary.txt"
echo "elapsed_seconds $(( $(date +%s) - start ))" >> "$OUT/summary.txt"
mutmut results --all true > "$OUT/results.txt" 2>&1 || mutmut results > "$OUT/results.txt" 2>&1 || true
mkdir -p "$OUT/survivors"
grep -E ": (survived|no tests)" "$OUT/results.txt" | sed 's/:.*//' | while read -r m; do
  mutmut show "$m" > "$OUT/survivors/$m.diff" 2>&1 || true
done
python3 - "$OUT" <<'PY'
import collections, re, sys
from pathlib import Path
out = Path(sys.argv[1])
status = collections.Counter(m.group(1) for line in (out / "results.txt").read_text().splitlines()
                             if (m := re.search(r":\s*([a-z][a-z ]+?)\s*$", line)))
with (out / "summary.txt").open("a") as f:
    f.write("== status counts\n")
    for k, v in sorted(status.items()):
        f.write(f"{k}: {v}\n")
PY
cat "$OUT/summary.txt"
