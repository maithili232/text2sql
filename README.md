# Do Agentic Text-to-SQL Pipelines Help?

Code, data, and per-question outputs for **"Do Agentic Text-to-SQL Pipelines Help? A Controlled
Two-Model Study on BIRD with Corrected Labels"** (paper source in
[`agentic-text2sql-study/paper/`](agentic-text2sql-study/paper/)).

We compare text-to-SQL pipeline architectures with the backbone model held fixed, on two backbones
(GPT-4o and Claude Haiku 5.5). Every prediction is scored against both the original and an
expert-corrected gold annotation of BIRD Mini-Dev ([Jin et al., 2026](https://arxiv.org/abs/2601.08778)).

## Main findings

| | GPT-4o | Claude Haiku 5.5 |
|---|---|---|
| Single-shot baseline, accuracy (random 200, corrected gold) | 71.0% | 77.5% |
| Best pipeline vs. baseline (95% CI) | +1.0 [−1.5, +3.5] | — |
| `decompose_verify` vs. baseline (95% CI) | −2.0 [−7.5, +3.5] | −1.5 [−6.5, +3.5] |
| `decompose_verify` cost vs. baseline | 5.0× | 3.6× |
| `decompose_verify` advantage lost under corrected labels (51 result-changing questions) | **+27.5 pts [5.9, 49.0]** | −5.9 [−23.5, +11.8] |

1. **No pipeline beats single-shot generation** on either backbone; execution-triggered repair almost
   never fires because nearly all failures execute but return the wrong answer.
2. **Label correction changes conclusions, backbone-dependently.** On GPT-4o, `decompose_verify`'s
   apparent advantage on mislabeled questions comes largely from faithfully following evidence hints
   that share the gold query's error; the effect does not appear on Haiku 5.5.

## Repository layout

```
agentic-text2sql-study/
  bird_agents.py         agent library (LangGraph): baseline, self_correction, schema_linking,
                         self_consistency, decompose_verify, baseline_anonymized; scoring
  bird_harness.py        evaluation harness: datasets, pinned question sets, budget caps,
                         per-question cost logging, Run objects
  bird_models.py         model-spec -> chat model; token/cost metering and list prices
  bird_stats.py          Wilson CI, exact McNemar, paired bootstrap, Holm
  bird_sql_agent.py      CLI:   python bird_sql_agent.py --help
  bird_eval_report.py    report: accuracy + CIs, paired tests, original-vs-corrected gold
  paper_stats.py         RQ2 interaction, repair-stage statistics -> results/paper_stats*.json
  make_fig_cost.py       Figure 1 (accuracy vs. cost)
  make_question_set.py   builds the 248-question set (random 200 + all corrected)
  rq2_cases.py           dumps RQ2 cases for qualitative analysis
  run_minidev_v1.ps1     exact commands for the GPT-4o experiments
  run_minidev_haiku.ps1  exact commands for the Haiku 5.5 experiments
  tool_use_*.py          a second task (tool use) for the harness; not part of the paper
  results/               every run: <run_id>.jsonl (one record per question) + _meta.json
  paper/                 LaTeX source, bibliography, figure
dev/
  corrected_minidev/     corrected Mini-Dev (Jin et al.) + builder of the dual-gold file
  synthetic/             small synthetic control (45 questions)
  synthetic_hard/        BIRD-like synthetic databases + 120 reviewed questions (future work)
```

## Setup

```bash
pip install -r requirements.txt          # tested with Python 3.13
```

API keys go in a `.env` file in this directory or any parent directory (it is git-ignored):

```
OPENAI_API_KEY=...
ANTHROPIC_API_KEY=...
```

**BIRD data (not included).** Download the BIRD dev set from <https://bird-bench.github.io/> and unzip
it so that `dev/dev_20240627/dev.json` and `dev/dev_20240627/dev_databases/<db_id>/<db_id>.sqlite`
exist. Then build the dual-gold Mini-Dev file (no API calls):

```bash
python dev/corrected_minidev/build_minidev.py
```

## Reproducing the paper

**Analysis only (free, no API calls)** — everything in the paper is computed from `results/`:

```bash
cd agentic-text2sql-study
# Table 1 (RQ1): random 200, corrected gold
python bird_eval_report.py --dataset bird_minidev --run_tag minidev_trial50,minidev_v1 \
    --agents baseline,self_correction,schema_linking,decompose_verify \
    --questions_file results/question_set_minidev_v1.json --part random
python bird_eval_report.py --dataset bird_minidev --run_tag haiku_v1 \
    --questions_file results/question_set_minidev_v1.json --part random
# Table 2 (RQ2) and repair statistics
python paper_stats.py
python paper_stats.py anthropic:claude-haiku-5-5 haiku_v1 baseline,decompose_verify
# Figure 1
python make_fig_cost.py
```

**Re-running the experiments (costs money).** The exact commands are in
[`run_minidev_v1.ps1`](agentic-text2sql-study/run_minidev_v1.ps1) (GPT-4o, about $10 at list
prices) and [`run_minidev_haiku.ps1`](agentic-text2sql-study/run_minidev_haiku.ps1) (Haiku 5.5,
about $0.50). Every run takes a hard `--budget_usd` cap and stops cleanly when it is reached.
Results will differ slightly from ours: API models are not fully deterministic.

## Licenses

- **Code and original synthetic data:** MIT — see [LICENSE](LICENSE).
- **BIRD / BIRD Mini-Dev** (not redistributed here except as below) and the **corrected Mini-Dev**
  files in `dev/corrected_minidev/` (Jin et al., 2026, derived from BIRD): CC BY-SA 4.0. Files derived
  from them in this repository are shared under the same license.

## Citation

```bibtex
@misc{lohakare2027agentictext2sql,
  title  = {Do Agentic Text-to-SQL Pipelines Help? A Controlled Two-Model Study on BIRD with Corrected Labels},
  author = {Lohakare, Akshat},
  year   = {2027},
  note   = {Workshop submission; update when published}
}
```

AI assistants were used in writing code, analysis, and drafting; all results were checked by the author.
