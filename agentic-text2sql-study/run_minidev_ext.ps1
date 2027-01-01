# Extension runs (Dec 22, 2026), approved: A-D below. Smoke test (run_tag smoke_ext_v1, 5 q, $0.086)
# passed for self_correction + schema_linking on both Claude models.
#
#   A  haiku   self_correction,schema_linking   v1 set (248)    tag haiku_ext_v1    cap $0.75
#   D  haiku   baseline,decompose_verify        rest set (248)  tag haiku_rest_v1   cap $1.00
#   B  sonnet  self_correction,schema_linking   v1 set (248)    tag sonnet_ext_v1   cap $6.00
#   C  sonnet  baseline,decompose_verify        rest set (248)  tag sonnet_rest_v1  cap $11.00
#
# Added Dec 31, 2026 (closes the "not run on GPT-6.2 Sol" gap). Smoke test (run_tag
# smoke_ext_sol_v1, 5 q, $0.052): ~$0.0044/q self_correction, ~$0.0060/q schema_linking
# -> ~$2.60 expected.
#   E  sol     self_correction,schema_linking   v1 set (248)    tag sol_ext_v1      cap $3.50
#
# Usage:  .\run_minidev_ext.ps1 haiku    (A then D)
#         .\run_minidev_ext.ps1 sonnet   (B then C)
#         .\run_minidev_ext.ps1 sol      (E)
# The streams hit different models, so they can run in parallel.
param([Parameter(Mandatory)][ValidateSet('haiku','sonnet','sol')][string]$Stream)

$v1   = 'results/question_set_minidev_v1.json'
$rest = 'results/question_set_minidev_rest.json'

if ($Stream -eq 'haiku') {
    $m = 'anthropic:claude-haiku-5-5'
    python -u bird_sql_agent.py --dataset bird_minidev --agent self_correction,schema_linking --model $m `
        --question_ids_file $v1 --question_set_key all --budget_usd 0.75 --run_tag haiku_ext_v1
    python -u bird_sql_agent.py --dataset bird_minidev --agent baseline,decompose_verify --model $m `
        --question_ids_file $rest --question_set_key all --budget_usd 1.00 --run_tag haiku_rest_v1
} elseif ($Stream -eq 'sol') {
    python -u bird_sql_agent.py --dataset bird_minidev --agent self_correction,schema_linking --model gpt-6.2-sol `
        --question_ids_file $v1 --question_set_key all --budget_usd 3.50 --run_tag sol_ext_v1
} else {
    $m = 'anthropic:claude-sonnet-5-5'
    python -u bird_sql_agent.py --dataset bird_minidev --agent self_correction,schema_linking --model $m `
        --question_ids_file $v1 --question_set_key all --budget_usd 6.00 --run_tag sonnet_ext_v1
    python -u bird_sql_agent.py --dataset bird_minidev --agent baseline,decompose_verify --model $m `
        --question_ids_file $rest --question_set_key all --budget_usd 11.00 --run_tag sonnet_rest_v1
}
Write-Output "`n$($Stream.ToUpper()) EXT STREAM DONE  $(Get-Date -Format 'HH:mm:ss')"
