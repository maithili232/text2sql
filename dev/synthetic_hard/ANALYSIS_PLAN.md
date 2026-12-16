# RQ3 analysis plan — written 2026-12-16, before any model was run on this set

**Question.** Does anonymizing schema identifiers hurt GPT-4o more on BIRD than on unseen,
BIRD-like databases? A larger drop on BIRD would indicate memorization of BIRD's schemas.

**Data.** `synthetic_hard`: 120 questions over two invented databases (`water_utility`,
`vet_clinic`), 36 simple / 60 moderate / 24 challenging, 119 with evidence hints. Drafted by
an AI assistant; reviewed by the author before any run (see `review.md`).

**Review status.** All 120 questions reviewed and accepted by the author (2026-12-16), with no
changes requested, before any model was run on this set.

**Fixed in advance:**
1. Model: GPT-4o (`gpt-4o`), temperature 0 — same as the BIRD runs.
2. Agents: `baseline` and `baseline_anonymized` (anonymizer v2, as in the paper).
3. Difficulty check, **using `baseline` results only**: if baseline accuracy is within
   ±10 points of its BIRD accuracy (71.0% on the random 200), proceed unchanged. Otherwise,
   revise question difficulty once (harder or easier), re-run `baseline` only, and proceed
   regardless of the second result. `baseline_anonymized` is never run before this step is
   final, and no question is changed after it is run.
4. Analysis: the drop (baseline − anonymized) on each dataset with a paired bootstrap 95% CI
   and exact McNemar test; the difference-in-differences (BIRD drop − synthetic_hard drop)
   with an independent bootstrap (10,000 resamples), exactly as in `paper_stats.py`.
5. Reporting: whatever the result, it is reported. A DiD interval excluding zero (positive)
   supports memorization; an interval around zero that excludes the observed BIRD-vs-easy-
   synthetic gap supports "the BIRD drop reflects schema difficulty, not memorization";
   anything else is reported as inconclusive. The original 45-question synthetic result
   stays in the paper as the first control.

**Budget.** ~$0.15 (baseline) + ~$0.20 (anonymized) on GPT-4o, hard cap $0.60 total.
