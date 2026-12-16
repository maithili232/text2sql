# Second backbone: Claude Haiku 5.5 (modern reasoning model; thinking always on, default
# effort, no custom temperature — see bird_models.py). Only the two agents that carry the
# RQ1/RQ2 findings, on the same 248-question set as the GPT-4o runs.
# Smoke test (5 questions, ~$0.01) measured ~$0.0005/q baseline, ~$0.0015/q decompose_verify
# -> ~$0.50 expected. Hard cap $1.00 across both agents.
#
# Report afterwards (Haiku only):
#   python bird_eval_report.py --dataset bird_minidev --run_tag haiku_v1 `
#       --questions_file results/question_set_minidev_v1.json --part random

python -u bird_sql_agent.py --dataset bird_minidev --agent baseline,decompose_verify `
    --model anthropic:claude-haiku-5-5 --question_ids_file results/question_set_minidev_v1.json `
    --question_set_key all --budget_usd 1.00 --run_tag haiku_v1
Write-Output "`nHAIKU RUN DONE  $(Get-Date -Format 'HH:mm:ss')"
