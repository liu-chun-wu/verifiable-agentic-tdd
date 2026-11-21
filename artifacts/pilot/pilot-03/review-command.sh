# Procedure I reviews for pilot-03 (guide C2 flags; D05 model and effort; D06 separate review workspace)
cd ~/ngtdd-workspace/review-pilot-03 && \
for reviewer in code-reviewer pr-test-analyzer; do
  date -u +%Y-%m-%dT%H:%M:%SZ
  claude -p "$(cat ~/projects/software_testing_final_project/operator/prompts/review.txt)" \
    --settings ~/projects/software_testing_final_project/operator/claude-agent-settings.json \
    --setting-sources project,local --strict-mcp-config \
    --model claude-opus-5-5 --effort high \
    --agent "$reviewer" --tools "Read" \
    --permission-prompts none < /dev/null \
    --output-format stream-json --verbose \
    > ~/projects/software_testing_final_project/artifacts/pilot/pilot-03/review-$reviewer.jsonl \
    2> ~/projects/software_testing_final_project/artifacts/pilot/pilot-03/review-$reviewer.stderr.txt
  echo "$reviewer exit $?"
done
date -u +%Y-%m-%dT%H:%M:%SZ
