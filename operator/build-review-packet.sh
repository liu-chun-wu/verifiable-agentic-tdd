#!/usr/bin/env bash
# Usage: build-review-packet.sh <attempt-evidence-dir> <review-dir>
# Builds a review workspace from frozen evidence. Run after F5 freezing.
set -euo pipefail
P=~/projects/software_testing_final_project
N=~/ngtdd-workspace/NoteGenius
EVID="$1"; REVIEW="$2"
test ! -e "$REVIEW"
mkdir -p "$REVIEW/.claude" "$REVIEW/packet/candidate" "$REVIEW/packet/records"
cp -r "$P/ecc-adapted/review/.claude/." "$REVIEW/.claude/"
cp "$P/ecc-adapted/LICENSE" "$REVIEW/.claude/ECC-LICENSE"
cp "$N/.agent-input/specification.md" "$REVIEW/packet/specification.md"
git -C "$N" diff HEAD -- backend/app01 ':!backend/app01/tests' > "$REVIEW/packet/candidate.diff" || true
(cd "$N/backend" && cp --parents app01/models.py app01/serializers.py app01/views.py app01/permissions.py "$REVIEW/packet/candidate/")
(cd "$N/backend" && find app01/tests -name '*.py' -print0 | xargs -0 cp --parents -t "$REVIEW/packet/candidate/")
(cd "$EVID/agent-records" && find . \( -name output.log -o -name command.json -o -name "*.md" -o -name "*.jsonl" -o -name "*.diff" \) -print0 | xargs -0 cp --parents -t "$REVIEW/packet/records/")
# Evaluation results (guide Procedure I inputs): coverage, mutation summary and triage,
# reference pass/fail counts, and the requirement mapping when it exists.
mkdir -p "$REVIEW/packet/evaluation"
for f in evaluation/05-agent-only-coverage-report.txt evaluation/reference-summary.json test-requirement-map.json; do
  if [ -f "$EVID/$f" ]; then cp "$EVID/$f" "$REVIEW/packet/evaluation/"; fi
done
for d in "$EVID"/evaluation/07-mutation*/; do
  for f in summary.txt triage.md; do
    if [ -f "$d$f" ]; then cp "$d$f" "$REVIEW/packet/evaluation/$(basename "$d")-$f"; fi
  done
done
(cd "$REVIEW/packet" && { echo "# Review packet manifest"; echo; echo "Built: $(date -u +%Y-%m-%dT%H:%M:%SZ)"; echo; echo '| File | SHA-256 |'; echo '| --- | --- |'; find . -type f ! -name MANIFEST.md -print0 | sort -z | xargs -0 sha256sum | awk '{print "| `" $2 "` | `" $1 "` |"}'; } > MANIFEST.md)
# Keep the manifest with the evidence: the packet is deleted after the reviews (Procedure I).
cp "$REVIEW/packet/MANIFEST.md" "$EVID/review-packet-manifest.md"
echo "packet files: $(find "$REVIEW/packet" -type f | wc -l)"
