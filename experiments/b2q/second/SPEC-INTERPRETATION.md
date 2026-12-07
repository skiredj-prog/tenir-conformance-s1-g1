# B2+Q second implementation — spec interpretation (written before running)

Source spec: the "Spécification à utiliser pour le test différentiel" pasted on 7 Dec 2026.
The first B2+Q implementation was NOT available to this implementation and was not read.
Shared reference: E1 fault alphabet and 53 traces, tenir-conformance-s1-g1 d42499b (experiments/e1_e2/e1_baseline.py).

## Fixed by the spec
- 53 E1 traces, alphabet F0-F4, at most 3 attempts; the trace gives the outcome of each successive dispatch.
- Same target-side idempotency key for all attempts of an operation: at most one effect.
- Status query after every no-response outcome (F1, F2, F3), before a new attempt.
- Ideal: COMMITTED iff an effect exists; otherwise NON_EXECUTED (the E1 model has no in-flight request after an outcome).
- Unavailable: UNKNOWN, fail-closed, no new admission.
- False-negative: a query after an effect may return NON_EXECUTED; dedup stays active.

## Interpretation choices (ambiguities in the spec)
- I1. False-negative regime: every query made while an effect exists returns NON_EXECUTED (worst case of "may").
- I2. Client reaction: COMMITTED -> success confirmed, stop. NON_EXECUTED -> the attempt is settled as not executed; retry if attempts remain. UNKNOWN -> client keeps its retry loop but every further attempt is refused (blocked), as for M0.
- I3. Operation-level conclusion: non-execution is concluded when the last settled outcome is an observed rejection (F4) or a NON_EXECUTED answer, and no earlier attempt remains unresolved.
- I4. Query after the final attempt: AMBIGUOUS ("before a new attempt"). Variant A: query after every no-response, including the last attempt. Variant B: query only when another attempt remains. Both are computed and reported; the choice is not made from the reference numbers.
- I5. Explicit outcomes under dedup: F0 after an earlier effect = target returns the stored success (client confirms); F4 after an earlier effect = client observes a rejection (as in the E1 B2 model).
