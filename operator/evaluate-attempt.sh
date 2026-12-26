#!/usr/bin/env bash
# Evaluate a frozen attempt (guide Procedure G) in temporary copies of the candidate.
# Usage: evaluate-attempt.sh ARTIFACT_DIR AGENT_TEST_DIR REFERENCE_TEST_FILE [--properties PROPERTY_TEST_FILE]
#   ARTIFACT_DIR         frozen attempt directory (holds candidate-backend.tar, candidate-tracked.diff)
#   AGENT_TEST_DIR       agent test package, relative to backend/ (e.g. app01/tests/agent/slice_01)
#   REFERENCE_TEST_FILE  executable hidden reference (operator/references/...)
#   --properties FILE    optional Hypothesis property file of the reference (D41). It runs with the evaluator
#                        environment (~/ngtdd-workspace/evaluator/.venv, operator/evaluator-requirements.lock.txt)
#                        twice on candidate and baseline (runs 02p, 03p and their -repeat runs, private);
#                        counterexamples go to the private counterexamples.json, and reference-summary.json
#                        gains a "properties" section with counts only. Without the flag nothing changes.
#
# Hidden-reference runs (02, 03) are recorded in the git-ignored operator/references/evaluations/<name>/
# (<slice>-<attempt> for formal attempts, the pilot folder name for pilots),
# so reference source never enters artifacts/. ARTIFACT_DIR/evaluation/ receives runs 01, 04, 05,
# diff-coverage.json (D41), and reference-summary.json (exit codes and pass/fail counts only). Snapshots are packed or slimmed
# per the CLAUDE.md retention policy.
set -euo pipefail
ATT=$(realpath "$1"); AGENT_TESTS=$2; REF=$(realpath "$3"); PROPS=""
if [ $# -gt 3 ]; then
  [ "$4" = "--properties" ] && [ $# -eq 5 ] || { echo "usage: $0 ARTIFACT_DIR AGENT_TEST_DIR REFERENCE_TEST_FILE [--properties FILE]"; exit 2; }
  PROPS=$(realpath "$5")
fi
EPY=~/ngtdd-workspace/evaluator/.venv/bin/python
[ -z "$PROPS" ] || "$EPY" -c "import hypothesis" || { echo "evaluator environment lacks Hypothesis: $EPY"; exit 1; }
P=~/projects/software_testing_final_project
PY=~/ngtdd-workspace/NoteGenius/.venv/bin/python
# Private-record name: pilot folders keep their own name (pilot-05); formal attempts get
# <slice>-<attempt> (slice-01-attempt-01), so attempt-01 of different slices cannot collide.
NAME=$(basename "$ATT"); case "$NAME" in attempt-*) NAME="$(basename "$(dirname "$ATT")")-$NAME";; esac
EV="$ATT/evaluation"; PRIV="$P/operator/references/evaluations/$NAME"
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
  if [ -n "$PROPS" ]; then  # separate package, so the example runs never import Hypothesis
    mkdir -p "$TMP/$tree/backend/reference_properties"; cp "$PROPS" "$TMP/$tree/backend/reference_properties/"
    touch "$TMP/$tree/backend/reference_properties/__init__.py"
  fi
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
if [ -n "$PROPS" ]; then  # D41: each property run twice; the repeat must give the same outcome and counterexamples
  for rep in "" -repeat; do
    run "$PRIV" 02p-properties-on-candidate$rep cand_ref $EPY -m pytest reference_properties -q -p no:cacheprovider --show-capture=no -W ignore::FutureWarning
    run "$PRIV" 03p-properties-on-baseline$rep  base_ref $EPY -m pytest reference_properties -q -p no:cacheprovider --show-capture=no -W ignore::FutureWarning
  done
fi

SCOPE="app01/models.py,app01/serializers.py,app01/views.py,app01/permissions.py"
export COVERAGE_FILE="$TMP/agent-only.coverage"
run "$EV" 05-agent-only-coverage-run cand $PY -m coverage run -m pytest "$AGENT_TESTS" -q -W ignore::FutureWarning
(cd "$TMP/cand/backend" && $PY -m coverage report -m --include="$SCOPE" > "$EV/05-agent-only-coverage-report.txt" \
  && $PY -m coverage json -q -o "$EV/agent-only-coverage.json" --include="$SCOPE")
python3 -c "import json;t=json.load(open('$EV/agent-only-coverage.json'))['totals'];print('agent-only coverage (fixed scope): statements %d/%d, branches %d/%d'%(t['covered_lines'],t['num_statements'],t['covered_branches'],t['num_branches']))"
# Diff coverage (D41): the agent-only suite over the production lines the attempt changed.
python3 "$P/operator/diff-coverage.py" "$ATT"

python3 - "$EV" "$PRIV" "$REF" "$PROPS" <<'PY'
import hashlib, json, re, shutil, sys, tarfile
from pathlib import Path
ev, priv, ref = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
props = Path(sys.argv[4]) if sys.argv[4] else None
h = lambda b: hashlib.sha256(b).hexdigest()

def counts(rec):
    out = (rec / "output.log").read_text()
    c = {k: int(n) for n, k in re.findall(r"(\d+) (passed|failed|error|errors|skipped)", out.splitlines()[-1] if out else "")}
    return {"exit_code": json.loads((rec / "command.json").read_text())["exit_code"], **c}

def falsifying(rec):
    """Hypothesis counterexamples in a run log: [{"test": ..., "example": ...}] (private, D11).
    A block starts at "Failing test case:" or "Falsifying example:" and holds the call and its
    "Draw N (label): value" lines; the self= line is dropped."""
    out, test, block = [], None, None
    for line in (rec / "output.log").read_text().splitlines():
        m = re.match(r"_+ (\S+) _+$", line)
        if m:
            test = m.group(1)
        content = line[1:].strip() if line.startswith("E ") else None
        if content is not None and content.startswith(("Failing test case:", "Falsifying example:")):
            block = [content]
            continue
        if block is not None:
            if content is not None and content.startswith(("Draw ", ")", "data=", "self=", "#")):
                if not content.startswith(("self=", "# The test sometimes")):
                    block.append(content)
                continue
            out.append({"test": test, "example": "\n".join(block)})
            block = None
    if block is not None:
        out.append({"test": test, "example": "\n".join(block)})
    return out

runs = sorted(r for r in priv.glob("0*") if r.is_dir())
summary = {"reference_sha256": h(ref.read_bytes()), "private_records": str(priv),
           "runs": {r.name: counts(r) for r in runs if "properties" not in r.name}}
if props:
    prop_runs = [r for r in runs if "properties" in r.name]
    examples = {r.name: falsifying(r) for r in prop_runs}
    (priv / "counterexamples.json").write_text(json.dumps(examples, indent=2, ensure_ascii=False) + "\n")
    text = props.read_text()
    first = {r.name: counts(r) for r in prop_runs if not r.name.endswith("-repeat")}
    reproducible = all(counts(r) == counts(priv / (r.name + "-repeat")) and examples[r.name] == examples.get(r.name + "-repeat")
                       for r in prop_runs if not r.name.endswith("-repeat"))
    m = re.search(r"max_examples\s*=\s*(\d+)", text)
    summary["properties"] = {
        "file_sha256": h(props.read_bytes()),
        "settings": {"max_examples": int(m.group(1)) if m else None, "derandomize": "derandomize=True" in text},
        "runs": first,
        "repeat_identical": reproducible,
        "counterexample_count": sum(len(v) for k, v in examples.items() if not k.endswith("-repeat")),
    }
    print(f"properties: {first}; repeat identical: {reproducible}")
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
