# RQ2 — DRAFT labels for the 27 decompose_verify cases (right under original gold, wrong under corrected)

**Status: drafted with an AI assistant (Claude); reviewed and accepted by the author, Dec 2026.**
Source cases: `rq2_cases_decompose_verify.md`. Labels describe *what the correction changed*, and
whether decompose_verify (DV) and baseline (B) followed the original annotation.

Of the 27, baseline was also right under the original gold in 15. The 12 cases where only DV
matched the original gold are marked ★ — these are the ones that make up DV's apparent advantage.

| q | DB | What the correction changed | Category | DV follows evidence hint literally? |
|---|---|---|---|---|
| 1531 ★ | debit_card | avg price per item: SUM(price)/SUM(amount) → SUM(price·amount)/SUM(amount); hint states the former | **Evidence-hint error** | yes |
| 880 ★ | formula_1 | % faster: divide by race 853 → by race 854; hint states the former. B divided by 854 (✓ corrected) | **Evidence-hint error** | yes |
| 892 ★ | formula_1 | "most points": max driverStandings.points → SUM(results.points); hint says max(points) | **Evidence-hint error** | yes |
| 930 ★ | formula_1 | rank = 0 → rank = 1; hint says min(rank), and min(rank) = 0 in the data | **Evidence-hint error** | yes |
| 791 ★ | superhero | average height: SUM/COUNT(all) → AVG over height > 0; hint gives SUM/COUNT(all heroes). DV revised *toward* the hint (attempts 2) | **Evidence-hint error** + data cleaning | yes |
| 83 ★ | california_schools | drop `Magnet = 1` (in the hint, not in the question). B omitted it (✓ corrected) | **Evidence-hint error** | yes |
| 402 | card_games | isTextless = 0 → 1 ("do not have a text box"); hint says 0. B also followed the hint | **Evidence-hint error** | yes (B too) |
| 1376 | student_club | single top row → all tied rows | Ties / LIMIT 1 | — |
| 1028 ★ | european_football_2 | single top team → all tied teams (B grouped by name, ✗ both) | Ties / LIMIT 1 | — |
| 736 | superhero | ORDER BY … LIMIT 1 → all rows with MIN | Ties / LIMIT 1 | — |
| 794 | superhero | ORDER BY … LIMIT 1 → all rows with MAX | Ties / LIMIT 1 | — |
| 671 | codebase_community | first badge → all users tied on MIN(Date) | Ties / LIMIT 1 | — |
| 349 | card_games | top card → all cards tied on max rulings | Ties / LIMIT 1 | — |
| 212 | toxicology | least numerous → all tied elements | Ties / LIMIT 1 | — |
| 773 | superhero | INNER → LEFT JOIN (keep heroes without publisher) | Join type | — |
| 557 ★ | codebase_community | INNER → LEFT JOIN in denominator | Join type | — |
| 347 ★ | card_games | INNER → LEFT JOIN (cards without rulings) | Join type | — |
| 750 | superhero | add weight_kg > 0 (zeros = missing) | Hidden data cleaning | — |
| 11 ★ | california_schools | add `School IS NOT NULL` | Hidden data cleaning | — |
| 24 | california_schools | add `rtype = 'S'` | Hidden data cleaning | — |
| 48 ★ | california_schools | add `school IS NOT NULL`; denominator drops County = 'Orange' (arguably debatable) | Hidden data cleaning / ambiguous | — |
| 744 | superhero | add "which publisher" column to the difference | Output shape | partly (hint gives only the difference) |
| 829 | superhero | same as 744 | Output shape | partly |
| 128 | financial | drop the count column (question asks only for districts) | Output shape | — |
| 1529 | debit_card | "amount spent" = SUM(Price) → SUM(Amount·Price) | Other semantics | — |
| 260 | toxicology | which atoms count for "triple-bond molecules containing p or br" | Other semantics / ambiguous | — |
| 194 ★ | financial | age: year difference → birthday-adjusted age. B did the precise version (✓ corrected) | Other semantics | — |

## Summary (draft)

| Category | All 27 | ★ DV-only gains (12) |
|---|---|---|
| Evidence-hint error (DV follows the erroneous hint) | 7 | **6** |
| Ties / LIMIT 1 | 7 | 1 |
| Join type (INNER vs LEFT) | 3 | 2 |
| Hidden data cleaning | 4 | 2 |
| Output shape | 3 | 0 |
| Other / ambiguous | 3 | 1 |

**Draft interpretation.** Half of DV's apparent advantage under the original gold (6 of 12 ★ cases)
comes from questions whose *evidence hint* contains the same error as the original gold SQL, which DV
then follows literally. This is consistent with DV's design: its planner prompt asks it to account for
"anything mentioned in the evidence", and its verifier checks the SQL against the plan. Baseline sees the
same hint but departs from it more often (in 2 of the 6, q880 and q83, baseline matched the corrected gold).

Caveats: single annotator; categories overlap (q791); the "ties" corrections arguably reflect a stricter
convention rather than errors; some corrections (q48, q260) are themselves debatable.
