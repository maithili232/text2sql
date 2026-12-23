# Hard-core error labels — DRAFT

**Status: drafted with an AI assistant (Claude); awaiting review by the author.**
Source: `error_hardcore.md` (14 questions of the random 200 that all four backbones' baselines
answer wrongly; corrected gold, format-tolerant extraction). Each label says whether the failure
is a genuine model error or a residual problem with the benchmark, using Jin et al. (2026)'s
E1–E4 where applicable.

| q | DB | What happens | Label |
|---|---|---|---|
| 1115 | european_football_2 | Hint: divide by **Landon's** rating; corrected gold divides by **Jordan's**. All 4 models follow the hint (25.3%) vs gold (33.9%). | **A. Hint–gold conflict** |
| 1243 | thrombosis_prediction | Hint's formula counts lab rows (SUM over rows); corrected gold counts distinct patients. All 4 follow the hint. | **A. Hint–gold conflict** |
| 1376 | student_club | Hint: MAX(spent/amount) per budget row; corrected gold aggregates per event and returns all 3 ties. All 4 follow the hint. | **A. Hint–gold conflict** (+ ties convention) |
| 1531 | debit_card_specializing | Hint: avg price = Total(price)/Total(amount); corrected gold uses SUM(price·amount)/SUM(amount). All 4 follow the hint. | **A. Hint–gold conflict** |
| 1175 | thrombosis_prediction | Hint defines age from "Examination Date" (Examination table); corrected gold uses Laboratory.Date. Models join Examination → empty/ambiguous/different. | **A. Hint–gold conflict** |
| 931 | formula_1 | Gold returns '202.484' (TEXT); all 4 return 202.484 (REAL). Same value. | **B. Evaluation artifact** (type) |
| 1029 | european_football_2 | Gold returns the 4 speeds only; all 4 return team name + speed (same speeds). | **B. Evaluation artifact** (extra column) |
| 726 | superhero | All 4 return name + height and keep zero/NULL heights; gold returns names only and drops height 0 (= missing). | **B. Evaluation artifact** (extra column + hidden data-cleaning filter) |
| 23 | california_schools | "Full street address": models add City/State/Zip and keep 3 rows with NULL school name; gold returns School+Street and filters NULL names. | **B. Evaluation artifact / E4** (output format + hidden filter) |
| 352 | card_games | "% of cards available in Chinese Simplified": gold = distinct cards with a translation / all cards; models = share of translation rows (hint formula's Count(id) is ambiguous between tables). | **C. Ambiguous (E4)** |
| 1189 | thrombosis_prediction | "20% higher than average": gold averages within the filtered subgroup; models average over all examinations. Hint doesn't say which. | **C. Ambiguous (E4)** |
| 639 | codebase_community | Gold joins tags.ExcerptPostId = postHistory.PostId (posts that are a tag's wiki excerpt); models count posts tagged `<r>` (more natural reading). | **D. Questionable gold logic (E1)** |
| 1387 | student_club | Gold adds position = 'Treasurer' ("entrusted to manage the budget"); nothing in the hint says so. Models return everyone with expenses. | **E. Domain knowledge missing from hint (E3)** |
| 416 | card_games | Models count joined translation rows (duplicated cards) instead of distinct cards; gold counts distinct cards. | **F. Model error** (join cardinality) |

## Summary (draft)

| Category | n |
|---|---|
| A. Hint–gold conflict (models follow the uncorrected hint) | 5 |
| B. Evaluation artifact (substantively right; metric rejects) | 4 |
| C. Ambiguous question or hint (E4) | 2 |
| D. Questionable gold logic (E1) | 1 |
| E. Domain knowledge missing from hint (E3) | 1 |
| F. Clear model error | 1 |

**Draft interpretation.** Only 1 of the 14 questions that defeat every backbone is a clear model
error. The largest group (5) arises because the SQL-only correction fixed the gold query but left the
evidence hint unchanged, so the hint now contradicts the gold and every model that follows the hint is
marked wrong. This complements RQ2: there, a pipeline gained by following hints that shared the
*original* gold's error; here, models lose by following hints that contradict the *corrected* gold.
