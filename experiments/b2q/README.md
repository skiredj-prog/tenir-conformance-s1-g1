# B2+Q — differential test of two implementations

B2+Q is the E1 baseline B2 (stateless PEP/PDP, target-side idempotency key reused on every attempt) plus a status query to the target after every no-response outcome. It is the comparator the manuscript (v7.2/v7.3, §8.3) names as missing. Three query regimes are modelled on the 53 E1 traces of `experiments/e1_e2/e1_baseline.py`: ideal (truthful), unavailable (UNKNOWN, fail-closed), false-negative (every query made after an effect answers NON_EXECUTED; deduplication still active).

This is a model-level calculation, not a runtime experiment and not a measurement of any deployed status API. It does not import the membrane.

## Two implementations

| | `first/` | `second/` |
|---|---|---|
| Written | 7 Dec 2026, local, by an AI-assisted session | 7 Dec 2026, from the written specification only, without reading `first/` |
| Code | `e1_b2q_status_query.py`, 8 tests, combinatorial cross-check | `b2q_second.py`, `mutations.py` |
| Provenance | no commit before this one; archive SHA-256 `cb00c8fc7cdb431911dab4e45884a3ba013a98930521743befb39a62dea74982` | interpretation hashed before running (`SPEC-INTERPRETATION.md`), outputs hashed before comparison (`FROZEN-SHA256SUMS`) |

The reference counts were known when `second/` was written, so its outputs are not a blind prediction. Both implementations come from the same author's environment; this is an internal differential test, not independent verification.

## Correction of 7 December 2026 (first implementation)

`first/before/` keeps the original code and outputs. On an explicit rejection (F4) the original rule was `noexec = not applied`, where `applied` is the target's hidden state. In the false-negative regime the client has been told NON_EXECUTED and then sees a rejection; nothing it observes says that an effect occurred, so in six traces the rule let ground truth decide the client's conclusion. The corrected rule is `noexec = not prior_unsettled`: a rejection establishes operation-level non-execution only if every earlier attempt was settled by an answer the client received. This is the literal E1 trace semantics used for B1, B2, M0 and M1.

Rows changed by the correction (false-negative regime, field `nonexecution_confirmed`, 0 → 1): F2-F4, F1-F2-F4, F2-F1-F4, F2-F2-F4, F2-F3-F4, F3-F2-F4. Wrong final non-execution conclusions: 19 → **25**. No other count changes.

## Principal results (literal E1 semantics)

| Regime | Duplicates | Non-execution established (no-effect traces) | Executions confirmed (effect traces) | Other |
|---|---:|---:|---:|---|
| Ideal | 0 | 15/15 | 38/38 | 93 status queries |
| Unavailable, fail-closed | 0 | 1/15 | 1/38 | 96 blocked attempts in 51 sequences |
| False-negative | 0 | 15/15 | 13/38 | 61 false answers in 31 sequences; **25** wrong final non-execution conclusions |

Sensitivity (`sensitivity_replay.py`, `sensitivity_report.json`): some idempotent targets replay the stored result of a key's first execution, so a rejection cannot follow an effect. Modelled by rewriting F4-after-effect as F0 (the same six traces) and applied to B2 and B2+Q alike, both implementations agree: B2 confirms 19/38 instead of the published 13/38, and the false-negative regime gives 19 wrong conclusions with 19/38 confirmed. The ideal and unavailable regimes are unchanged. Because it changes the published B2 baseline, this reading is a sensitivity analysis only. Without a query after the last attempt, the ideal regime makes 81 queries and confirms 34/38.

## Checks (`compare.py`, run in CI)

1. Both implementations agree on all 159 rows (53 traces × 3 regimes, six fields each).
2. Both decide from observations only: in the false-negative regime, replacing every F2 by F1 (indistinguishable to the client) leaves their conclusions unchanged.
3. The pre-correction rule, injected as a mutant, is caught by check 2.
4. The correction changes exactly the six rows listed above.
5. The principal false-negative result is 25 wrong conclusions with 13/38 confirmed.

`second/mutations.py` additionally checks that removing deduplication creates duplicates, that a lying ideal query is detected, and that removing fail-closed removes the 96 blocks.

## Reproduce

```bash
cd experiments/b2q
python first/e1_b2q_status_query.py          # writes first/b2q_results.json and first/b2q_per_sequence.csv
(cd first && python -m unittest -v test_e1_b2q_status_query && python independent_combinatorial_crosscheck.py)
(cd second && python b2q_second.py --out results-second.json && python mutations.py)
python compare.py                             # writes compare_report.json; non-zero exit on any failed check
python sensitivity_replay.py                  # writes sensitivity_report.json; non-zero exit on disagreement
```
