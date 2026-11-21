cd ~/ngtdd-workspace/NoteGenius && source .venv/bin/activate && \
date -u +%Y-%m-%dT%H:%M:%SZ && \
timeout 90m claude -p "$(cat ~/projects/software_testing_final_project/operator/prompts/pilot-03.txt)" \
  --settings ~/projects/software_testing_final_project/operator/claude-impl-settings.json \
  --setting-sources project,local --strict-mcp-config \
  --tools "Bash,Read,Edit,Write,Skill" \
  --model claude-opus-5-5 --effort high \
  --permission-mode acceptEdits --permission-prompts none \
  --max-budget-usd 30 \
  --output-format stream-json --verbose < /dev/null \
  > ~/projects/software_testing_final_project/artifacts/pilot/pilot-03/transcript.jsonl \
  2> ~/projects/software_testing_final_project/artifacts/pilot/pilot-03/stderr.txt
echo "exit $?"; date -u +%Y-%m-%dT%H:%M:%SZ
