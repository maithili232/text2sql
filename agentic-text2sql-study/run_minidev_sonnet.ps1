# Third backbone: Claude Sonnet 5.5 (reasoning model; default effort; no custom temperature;
# structured outputs via native JSON schema — see bird_models.with_structured). Same two agents
# and 248-question set as the Haiku runs. Smoke test (5 q): ~$0.0066/q baseline,
# ~$0.0234/q decompose_verify -> ~$7.50 expected. Hard cap $11 across both agents.
# No server-side model fallback (a silent switch would mix backbones); refusals are logged.
#
# Report:  python bird_eval_report.py --dataset bird_minidev --run_tag sonnet_v1 `
#              --questions_file results/question_set_minidev_v1.json --part random

python -u bird_sql_agent.py --dataset bird_minidev --agent baseline,decompose_verify `
    --model anthropic:claude-sonnet-5-5 --question_ids_file results/question_set_minidev_v1.json `
    --question_set_key all --budget_usd 11.00 --run_tag sonnet_v1
Write-Output "`nSONNET RUN DONE  $(Get-Date -Format 'HH:mm:ss')"
