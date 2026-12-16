# Main paper experiments, GPT-4o, budget plan (~$9.30 expected, hard caps total $10.65).
# Reuses the 50-question trial (run_tag minidev_trial50) for baseline / decompose_verify /
# self_correction / schema_linking: those agents run only the 198 questions the trial
# did not cover ("new_vs_trial"). The anonymized baseline is re-run on all 248 because
# the trial used the old (flawed) anonymizer. self_consistency is dropped (no gain in
# either trial at ~5x the cost of baseline).
#
# Steps are in priority order: if money runs short, the most important results finish first.
# Each step's --budget_usd is a hard stop (records so far are kept).
#
# Report afterwards:
#   python bird_eval_report.py --dataset bird_minidev --run_tag minidev_trial50,minidev_v1 `
#       --agents baseline,decompose_verify,self_correction,schema_linking,baseline_anonymized `
#       --questions_file results/question_set_minidev_v1.json --part random      # RQ1
#   ... --part corrected                                                          # RQ2
#   python bird_eval_report.py --dataset synthetic_dev --run_tag synth_v1         # RQ3 control

$ErrorActionPreference = "Continue"
$Q = "results/question_set_minidev_v1.json"

function Invoke-Step($label, [string[]]$cliArgs) {
    Write-Output "`n==================== $label ====================  $(Get-Date -Format 'HH:mm:ss')"
    python -u bird_sql_agent.py @cliArgs
}

Invoke-Step "1/6 baseline (198 new)"           @("--dataset","bird_minidev","--agent","baseline","--model","gpt-4o","--question_ids_file",$Q,"--question_set_key","new_vs_trial","--budget_usd","1.20","--run_tag","minidev_v1")
Invoke-Step "2/6 baseline_anonymized (248)"    @("--dataset","bird_minidev","--agent","baseline_anonymized","--model","gpt-4o","--question_ids_file",$Q,"--question_set_key","all","--budget_usd","1.50","--run_tag","minidev_v1")
Invoke-Step "3/6 synthetic control (45 x 2)"   @("--dataset","synthetic_dev","--agent","baseline,baseline_anonymized","--model","gpt-4o","--n","45","--no-stratified","--budget_usd","0.35","--run_tag","synth_v1")
Invoke-Step "4/6 decompose_verify (198 new)"   @("--dataset","bird_minidev","--agent","decompose_verify","--model","gpt-4o","--question_ids_file",$Q,"--question_set_key","new_vs_trial","--budget_usd","4.80","--run_tag","minidev_v1")
Invoke-Step "5/6 self_correction (198 new)"    @("--dataset","bird_minidev","--agent","self_correction","--model","gpt-4o","--question_ids_file",$Q,"--question_set_key","new_vs_trial","--budget_usd","1.20","--run_tag","minidev_v1")
Invoke-Step "6/6 schema_linking (198 new)"     @("--dataset","bird_minidev","--agent","schema_linking","--model","gpt-4o","--question_ids_file",$Q,"--question_set_key","new_vs_trial","--budget_usd","1.60","--run_tag","minidev_v1")

Write-Output "`nALL STEPS DONE  $(Get-Date -Format 'HH:mm:ss')"
