# Fourth backbone: OpenAI gpt-6.2-sol (current-generation reasoning model; default reasoning
# effort; temperature left at the model default, the only value it accepts). Same two agents
# and 248-question set. Smoke test (5 q): ~$0.0044/q baseline, ~$0.0130/q decompose_verify
# -> ~$4.30 expected at $2/$10 per 1M tokens. Hard cap $6 across both agents.
#
# Report:  python bird_eval_report.py --dataset bird_minidev --run_tag sol_v1 `
#              --questions_file results/question_set_minidev_v1.json --part random

python -u bird_sql_agent.py --dataset bird_minidev --agent baseline,decompose_verify `
    --model gpt-6.2-sol --question_ids_file results/question_set_minidev_v1.json `
    --question_set_key all --budget_usd 6.00 --run_tag sol_v1
Write-Output "`nSOL RUN DONE  $(Get-Date -Format 'HH:mm:ss')"
