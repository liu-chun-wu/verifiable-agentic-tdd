#!/usr/bin/env bash
# Bounded mutation analysis of a frozen attempt (guide Procedure H) in a disposable copy.
# Usage: mutation-attempt.sh ARTIFACT_DIR AGENT_TEST_DIR TARGET_MODULE [LABEL]
#   e.g. mutation-attempt.sh artifacts/pilot/pilot-02 app01/tests/agent/pilot_02 app01/serializers.py
# Mutates TARGET_MODULE only and kills mutants with the agent-generated tests only.
# Outputs: ARTIFACT_DIR/evaluation/07-mutation[-LABEL]/ (config, console log, results, survivor diffs).
set -euo pipefail
ATT=$(realpath "$1"); AGENT_TESTS=$2; TARGET=$3; LABEL=${4:+-$4}
VENV=~/ngtdd-workspace/NoteGenius/.venv
OUT="$ATT/evaluation/07-mutation$LABEL"; test ! -e "$OUT"; mkdir -p "$OUT"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
tar -xf "$ATT/candidate-backend.tar" -C "$TMP"
cd "$TMP/backend"
cat > pyproject.toml <<EOF
[tool.mutmut]
source_paths = ["app01/"]
only_mutate = ["$TARGET"]
do_not_mutate = ["app01/tests/*", "app01/migrations/*"]
also_copy = ["Test/", "pytest.ini", "conftest.py", "manage.py"]
pytest_add_cli_args_test_selection = ["$AGENT_TESTS"]
use_git_change_detection = false
EOF
cp pyproject.toml "$OUT/pyproject.toml"
export PATH="$VENV/bin:$PATH"
{
  echo "mutmut $(mutmut --version | awk '{print $NF}'); target $TARGET; tests $AGENT_TESTS"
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
