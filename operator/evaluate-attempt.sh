#!/usr/bin/env bash
# Evaluate a frozen attempt (guide Procedure G) in temporary copies of the candidate.
# Usage: evaluate-attempt.sh ARTIFACT_DIR AGENT_TEST_DIR REFERENCE_TEST_FILE
#   ARTIFACT_DIR         frozen attempt directory (holds candidate-backend.tar, candidate-tracked.diff)
#   AGENT_TEST_DIR       agent test package, relative to backend/ (e.g. app01/tests/agent/slice_01)
#   REFERENCE_TEST_FILE  executable hidden reference (operator/references/...)
#
# Hidden-reference runs (02, 03) are recorded in the git-ignored operator/references/evaluations/<attempt>/,
# so reference source never enters artifacts/. ARTIFACT_DIR/evaluation/ receives runs 01, 04, 05 and
# reference-summary.json (exit codes and pass/fail counts only). Snapshots are packed or slimmed
# per the CLAUDE.md retention policy.
set -euo pipefail
ATT=$(realpath "$1"); AGENT_TESTS=$2; REF=$(realpath "$3")
P=~/projects/software_testing_final_project
PY=~/ngtdd-workspace/NoteGenius/.venv/bin/python
EV="$ATT/evaluation"; PRIV="$P/operator/references/evaluations/$(basename "$ATT")"
test ! -e "$EV"; test ! -e "$PRIV"; mkdir -p "$EV" "$PRIV"
git -C "$P" check-ignore -q "$PRIV" || { echo "refusing: $PRIV is not git-ignored"; exit 1; }
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT

# Four trees: candidate and baseline, each with and without the hidden reference.
for tree in cand base cand_ref base_ref; do
  mkdir -p "$TMP/$tree"; tar -xf "$ATT/candidate-backend.tar" -C "$TMP/$tree"
done
# Baseline = candidate with the tracked implementation diff reversed (agent tests stay in place).
# git apply lets the first matching pattern decide and its * also matches /, so --exclude comes first:
# formal attempts commit their tests, so the diff contains them (found in pilot-04, D39).
for tree in base base_ref; do
  (cd "$TMP/$tree" && git apply -R --exclude='backend/app01/tests*' --include='backend/app01/*.py' "$ATT/candidate-tracked.diff")
done
for tree in cand_ref base_ref; do
  mkdir -p "$TMP/$tree/backend/reference_tests"; cp "$REF" "$TMP/$tree/backend/reference_tests/"
  touch "$TMP/$tree/backend/reference_tests/__init__.py"
done

run () { # out-dir record-name tree command...
  local out=$1 name=$2 tree=$3; shift 3
  (cd "$TMP/$tree/backend" && $PY ../tools/record_command.py "$out/$name" -- "$@") || true
  printf '%-30s exit=%s  %s\n' "$name" "$(python3 -c "import json;print(json.load(open('$out/$name/command.json'))['exit_code'])")" \
    "$(grep -E '[0-9]+ (passed|failed)' "$out/$name/output.log" | tail -1 | sed 's/ in .*//')"
}
run "$EV"   01-replay-suite-on-candidate cand     $PY -m pytest app01 -q -W ignore::FutureWarning
run "$PRIV" 02-reference-on-candidate    cand_ref $PY -m pytest reference_tests -q -W ignore::FutureWarning
run "$PRIV" 03-reference-on-baseline     base_ref $PY -m pytest reference_tests -q -W ignore::FutureWarning
run "$EV"   04-agent-tests-on-baseline   base     $PY -m pytest "$AGENT_TESTS" -q -W ignore::FutureWarning

SCOPE="app01/models.py,app01/serializers.py,app01/views.py,app01/permissions.py"
export COVERAGE_FILE="$TMP/agent-only.coverage"
run "$EV" 05-agent-only-coverage-run cand $PY -m coverage run -m pytest "$AGENT_TESTS" -q -W ignore::FutureWarning
(cd "$TMP/cand/backend" && $PY -m coverage report -m --include="$SCOPE" > "$EV/05-agent-only-coverage-report.txt" \
  && $PY -m coverage json -q -o "$EV/agent-only-coverage.json" --include="$SCOPE")
python3 -c "import json;t=json.load(open('$EV/agent-only-coverage.json'))['totals'];print('agent-only coverage (fixed scope): statements %d/%d, branches %d/%d'%(t['covered_lines'],t['num_statements'],t['covered_branches'],t['num_branches']))"

python3 - "$EV" "$PRIV" "$REF" <<'PY'
import hashlib, json, re, shutil, sys, tarfile
from pathlib import Path
ev, priv, ref = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
h = lambda b: hashlib.sha256(b).hexdigest()

def counts(rec):
    out = (rec / "output.log").read_text()
    c = {k: int(n) for n, k in re.findall(r"(\d+) (passed|failed|error|errors|skipped)", out.splitlines()[-1] if out else "")}
    return {"exit_code": json.loads((rec / "command.json").read_text())["exit_code"], **c}

summary = {"reference_sha256": h(ref.read_bytes()), "private_records": str(priv),
           "runs": {r.name: counts(r) for r in sorted(priv.glob("0*")) if r.is_dir()}}
(ev / "reference-summary.json").write_text(json.dumps(summary, indent=2) + "\n")

def pack(base, arch):
    dirs = sorted(p for p in base.glob("*/*") if p.is_dir() and p.name in ("before", "after"))
    loose = {str(f.relative_to(base)): h(f.read_bytes()) for d in dirs for f in d.rglob("*") if f.is_file()}
    with tarfile.open(arch, "w:gz") as t:
        for d in dirs: t.add(d, arcname=str(d.relative_to(base)))
    with tarfile.open(arch, "r:gz") as t:
        assert {m.name: h(t.extractfile(m).read()) for m in t.getmembers() if m.isfile()} == loose
    for d in dirs: shutil.rmtree(d)
    return len(loose)

print(f"packed {pack(ev, ev.parent / 'evaluation-snapshots.tar.gz')} evaluation snapshot files")
print(f"packed {pack(priv, priv / 'snapshots.tar.gz')} private reference-run snapshot files")
PY
# Slim the public evaluation snapshots against the frozen candidate (verified rebuild first).
python3 "$P/operator/index-snapshots.py" "$ATT" "$ATT/candidate-backend.tar" \
  --records evaluation --archive evaluation-snapshots.tar.gz --no-index --slim
