# Do Agentic Text-to-SQL Pipelines Help?

Code, data, and per-question outputs for **"Do Agentic Text-to-SQL Pipelines Help? Label Noise and
Output Format Inflate the Gains: A Controlled Four-Model Study on BIRD"**.

**Paper:** [PDF](agentic-text2sql-study/paper/paper.pdf) · LaTeX source in
[`agentic-text2sql-study/paper/`](agentic-text2sql-study/paper/) · arXiv: coming soon

We compare text-to-SQL pipeline architectures with the backbone model held fixed, on four backbones
(GPT-4o, GPT-6.2 Sol, Claude Haiku 5.5, Claude Sonnet 5.5). Every prediction is scored against both
the original and an expert-corrected gold annotation of BIRD Mini-Dev
([Jin et al., 2026](https://arxiv.org/abs/2601.08778)).

## Main findings

`decompose_verify` vs. single-shot `baseline` (random 200 questions, corrected gold, 95% CIs):

| Backbone | Baseline acc. | Δ accuracy (strict) | Δ accuracy (format-tolerant) | Advantage lost under corrected labels (51 q) | Cost vs. baseline |
|---|---|---|---|---|---|
| GPT-4o | 71.0% | −2.0 [−7.5, +3.5] | −2.0 | **+27.5 [+5.9, +49.0]** | 5.0× |
| GPT-6.2 Sol | 81.0% | +1.0 [−3.0, +5.0] | +1.0 | −3.9 [−15.7, +5.9] | 3.2× |
| Claude Haiku 5.5 | 77.5% | −1.5 [−6.5, +3.5] | −1.5 | −5.9 [−23.5, +11.8] | 3.6× |
| Claude Sonnet 5.5 | 81.0% | **+7.5 [+3.0, +12.0]** | +3.5 [−0.5, +7.5] | −5.9 [−25.5, +11.8] | 3.7× |

`self_correction` and `schema_linking` vs. `baseline` (random 200, corrected gold):

| Backbone | Agent | Δ accuracy (strict) | Δ accuracy (format-tolerant) | Cost vs. baseline |
|---|---|---|---|---|
| GPT-4o | `self_correction` | +1.0 [−1.5, +3.5] | +1.0 | 1.0× |
| GPT-4o | `schema_linking` | +0.5 [−4.0, +5.0] | +0.5 | 1.4× |
| GPT-6.2 Sol | `self_correction` | +2.0 [−1.5, +5.5] | +2.0 | 1.0× |
| GPT-6.2 Sol | `schema_linking` | +1.5 [−2.5, +5.5] | +1.5 | 1.5× |
| Claude Haiku 5.5 | `self_correction` | +2.5 [−1.0, +6.0] | +2.5 | 1.0× |
| Claude Haiku 5.5 | `schema_linking` | −1.0 [−5.5, +3.5] | −1.0 | 1.4× |
| Claude Sonnet 5.5 | `self_correction` | +4.0 [+0.0, +8.0] | **0.0** [−3.0, +3.0] | 1.0× |
| Claude Sonnet 5.5 | `schema_linking` | **+6.5 [+3.0, +10.5]** | +2.5 [0.0, +5.0] | 1.5× |

And `decompose_verify` vs. `baseline` on the **full Mini-Dev (496 questions)**: Sonnet 5.5 +5.8
[+3.4, +8.3] strict, **+3.2 [+1.0, +5.4]** format-tolerant (p = 0.007); Haiku 5.5 −0.8 [−3.8, +2.2].

Measurement artifacts inflate the pipeline gains:

1. **Label noise.** On GPT-4o, `decompose_verify`'s apparent advantage on mislabeled questions comes
   largely from faithfully following evidence hints that share the gold query's error. Absent on the
   three current-generation backbones and for the other pipelines.
2. **Output format.** On Sonnet 5.5 every pipeline beats the baseline under strict scoring, mostly
   because the baseline occasionally writes prose before its SQL. `self_correction`'s gain comes
   entirely from re-running those failures and vanishes under format-tolerant extraction
   (`rescore_lenient.py`); `decompose_verify`'s halves.
3. **A small residual gain on one backbone.** Over the full Mini-Dev, `decompose_verify` keeps about
   3 points on Sonnet 5.5 at 3.7× the cost. It is significant only under corrected labels (+2.2,
   p = 0.09 against original labels; +2.4, p = 0.08 without the corrected questions). No pipeline
   significantly beats single-shot generation on the other three backbones, and execution-triggered
   repair almost never fires except to fix format (Sonnet) or the occasional timeout (Sol, 5 of 200).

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
  rescore_lenient.py     format-tolerant re-scoring of failed predictions -> results/lenient_rescore.json
  full_minidev_stats.py  strict vs format-tolerant paired tests (random 200, full 496, robustness)
  make_fig_cost.py       Figures 1-2 (accuracy vs. cost; per-backbone forest plot)
  make_question_set.py   builds the 248-question set (random 200 + all corrected)
  make_rest_set.py       builds the other 248 scorable Mini-Dev questions (full-496 extension)
  rq2_cases.py           dumps RQ2 cases for qualitative analysis
  run_minidev_*.ps1      exact commands for each backbone's experiments
                         (v1 = GPT-4o, haiku, sonnet, sol; ext = extra agents on Haiku/Sonnet/Sol
                         + full Mini-Dev on Haiku/Sonnet)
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
python bird_eval_report.py --dataset bird_minidev --run_tag haiku_v1,haiku_ext_v1 \
    --questions_file results/question_set_minidev_v1.json --part random
#   (repeat with --run_tag sonnet_v1,sonnet_ext_v1 and sol_v1,sol_ext_v1 for the other backbones)
# RQ2 table and repair statistics
python paper_stats.py
python paper_stats.py anthropic:claude-haiku-5-5 haiku_v1,haiku_ext_v1 baseline,self_correction,schema_linking,decompose_verify
python paper_stats.py gpt-6.2-sol sol_v1,sol_ext_v1 baseline,self_correction,schema_linking,decompose_verify
python paper_stats.py anthropic:claude-sonnet-5-5 sonnet_v1,sonnet_ext_v1 baseline,self_correction,schema_linking,decompose_verify
# Format-tolerant sensitivity analysis, then Figures 1-2
python rescore_lenient.py
python make_fig_cost.py
# Format-tolerant Table 1 deltas and the full-Mini-Dev table (needs rescore_lenient.py first)
python full_minidev_stats.py
```

**Re-running the experiments (costs money).** The exact commands are in
`agentic-text2sql-study/run_minidev_*.ps1`: GPT-4o (`v1`, about $10 at list prices), GPT-6.2 Sol
(`sol`, about $4.30), Claude Haiku 5.5 (`haiku`, about $0.50), Claude Sonnet 5.5 (`sonnet`, about
$7.70), and the extension runs (`ext haiku`, about $0.75; `ext sonnet`, about $11.90; `ext sol`,
about $2.60). Every run
takes a hard `--budget_usd` cap and stops cleanly when it is reached.
Results will differ slightly from ours: API models are not fully deterministic.

## Licenses

- **Code and original synthetic data:** MIT — see [LICENSE](LICENSE).
- **BIRD / BIRD Mini-Dev** (not redistributed here except as below) and the **corrected Mini-Dev**
  files in `dev/corrected_minidev/` (Jin et al., 2026, derived from BIRD): CC BY-SA 4.0. Files derived
  from them in this repository are shared under the same license.

## Citation

```bibtex
@misc{lohakare2027agentictext2sql,
  title  = {Do Agentic Text-to-SQL Pipelines Help? Label Noise and Output Format Inflate the Gains: A Controlled Four-Model Study on BIRD},
  author = {Lohakare, Akshat},
  year   = {2027},
  note   = {Workshop submission; update when published}
}
```

AI assistants were used in writing code, analysis, and drafting; all results were checked by the author.
