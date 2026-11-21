cd ~/ngtdd-workspace/NoteGenius && source .venv/bin/activate && \
timeout 90m claude -p "$(cat ~/projects/software_testing_final_project/operator/prompts/pilot-01.txt)" \
  --settings ~/projects/software_testing_final_project/operator/claude-impl-settings.json \
  --setting-sources project,local --strict-mcp-config \
  --tools "Bash,Read,Edit,Write,Skill" \
  --model claude-opus-5-5 --effort high \
  --permission-mode acceptEdits --permission-prompts none \
  --max-budget-usd 30 \
  --output-format stream-json --verbose < /dev/null \
  > ~/projects/software_testing_final_project/artifacts/pilot/pilot-01/transcript.jsonl \
  2> ~/projects/software_testing_final_project/artifacts/pilot/pilot-01/stderr.txt
echo "exit $?" > ~/projects/software_testing_final_project/artifacts/pilot/pilot-01/exit-status.txt
date -u +%Y-%m-%dT%H:%M:%SZ > ~/projects/software_testing_final_project/artifacts/pilot/pilot-01/finished_at.txt
