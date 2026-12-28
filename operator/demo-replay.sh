#!/usr/bin/env bash
# Deterministic class replay of a frozen attempt; needs no AI service.
# Usage: demo-replay.sh ARTIFACT_DIR AGENT_TEST_DIR
#   e.g. demo-replay.sh artifacts/pilot/pilot-02 app01/tests/agent/pilot_02
# 1) Runs the full suite on the frozen candidate (the GREEN state).
# 2) Reverts only the implementation change and reruns the agent tests (the RED state).
set -uo pipefail
ATT=$(realpath "$1"); AGENT_TESTS=$2
PY=${NOTEGENIUS_PY:-$HOME/ngtdd-workspace/NoteGenius/.venv/bin/python}  # Python of a venv with requirements-test.lock.txt
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
tar -xf "$ATT/candidate-backend.tar" -C "$TMP"
cd "$TMP/backend"
echo "== GREEN: candidate with the agent's change"
$PY -m pytest app01 -q -p no:cacheprovider -W ignore::FutureWarning | tail -1
# git apply uses the first matching pattern, so the test exclusion must come first.
(cd "$TMP" && git apply -R --exclude='backend/app01/tests*' --include='backend/app01/*.py' "$ATT/candidate-tracked.diff")
echo "== RED: same tests with the implementation change reverted"
$PY -m pytest "$AGENT_TESTS" -q -p no:cacheprovider -W ignore::FutureWarning --tb=line \
  | grep -E "^FAILED|^/.*(Error|assert)|passed|failed" | sed -e 's/ - .*//' -e 's|^.*/test_|  test_|'
exit 0
