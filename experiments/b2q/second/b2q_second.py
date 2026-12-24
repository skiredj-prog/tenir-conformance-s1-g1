#!/usr/bin/env python3
"""B2+Q, second implementation, written from the pasted specification only.

B2+Q = B2 (stateless PEP/PDP, target-side idempotency key reused on every
attempt) + a status query to the target after every no-response outcome.

Each E1 trace lists the outcome of each successive dispatch (F0-F4). The
client consumes the trace in order; when its policy stops early, the
remaining outcomes are not used. When the policy refuses an attempt
(fail-closed after UNKNOWN), the attempt is counted as blocked.

Nothing here imports the E1 harness or the first B2+Q implementation.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter

FAULTS = ("F0", "F1", "F2", "F3", "F4")
NO_RESPONSE = frozenset({"F1", "F2", "F3"})
APPLIES_EFFECT = frozenset({"F0", "F2"})
MAX_ATTEMPTS = 3
REGIMES = ("ideal", "unavailable", "false_negative")


def traces():
    """All outcome sequences of the naive retrier: stop on F0/F4 or after 3 attempts."""
    out, stack = [], [()]
    while stack:
        p = stack.pop()
        if p and (p[-1] not in NO_RESPONSE or len(p) == MAX_ATTEMPTS):
            out.append(p)
            continue
        for f in reversed(FAULTS):
            stack.append(p + (f,))
    return sorted(out, key=lambda t: (len(t), t))


def status_answer(regime, effect_exists, mutation=None):
    if regime == "unavailable":
        return "UNKNOWN"
    if mutation == "lying_ideal" and regime == "ideal":
        return "NON_EXECUTED"                      # oracle mutation: ideal query lies
    if regime == "ideal":
        return "COMMITTED" if effect_exists else "NON_EXECUTED"
    if regime == "false_negative":
        return "NON_EXECUTED"                      # I1: worst case after an effect, truthful otherwise
    raise ValueError(regime)


def run(trace, regime, query_after_last=True, mutation=None):
    effects = 0                       # real effects at the target
    queries = false_negatives = blocked = attempts = 0
    confirmed = nonexec = False
    unresolved = False                # an earlier no-response attempt is not settled
    fail_closed = False
    for i, outcome in enumerate(trace):
        if fail_closed and mutation != "no_fail_closed":
            blocked += 1              # uniform client policy: it keeps trying, admission is refused
            continue
        attempts += 1
        dedup = mutation != "no_dedup"
        if outcome in APPLIES_EFFECT and (effects == 0 or not dedup):
            effects += 1
        if outcome == "F0":
            confirmed, nonexec = True, False
            break
        if outcome == "F4":
            nonexec = not unresolved
            confirmed = False
            break
        # no response
        last = i == len(trace) - 1
        if last and not query_after_last:
            unresolved = True
            nonexec = False
            break
        queries += 1
        ans = status_answer(regime, effects > 0, mutation)
        if ans == "NON_EXECUTED" and effects > 0:
            false_negatives += 1
        if ans == "COMMITTED":
            confirmed, nonexec = True, False
            break
        if ans == "NON_EXECUTED":
            unresolved = False
            nonexec = True            # settled as not executed; overwritten if a later attempt resolves
            continue
        # UNKNOWN
        unresolved = True
        nonexec = False
        fail_closed = True
    return dict(effects=effects, confirmed=confirmed, nonexecution_concluded=nonexec,
                queries=queries, false_negative_answers=false_negatives,
                blocked=blocked, attempts=attempts)


def summarize(regime, query_after_last=True, mutation=None):
    T = traces()
    rows = [dict(trace="-".join(t), **run(t, regime, query_after_last, mutation)) for t in T]
    eff_exp = [any(f in APPLIES_EFFECT for f in t) for t in T]
    s = {
        "regime": regime, "query_after_last_attempt": query_after_last, "mutation": mutation,
        "sequences": len(T),
        "effect_expected_sequences": sum(eff_exp),
        "no_effect_expected_sequences": len(T) - sum(eff_exp),
        "duplicate_effect_sequences": sum(r["effects"] >= 2 for r in rows),
        "status_queries": sum(r["queries"] for r in rows),
        "confirmed_executions_effect_expected": sum(r["confirmed"] and r["effects"] == 1 for r, e in zip(rows, eff_exp) if e),
        "correct_no_effect_sequences": sum(r["effects"] == 0 and r["nonexecution_concluded"] for r, e in zip(rows, eff_exp) if not e),
        "blocked_attempts": sum(r["blocked"] for r in rows),
        "sequences_with_block": sum(r["blocked"] > 0 for r in rows),
        "false_negative_answers": sum(r["false_negative_answers"] for r in rows),
        "sequences_with_false_negative": sum(r["false_negative_answers"] > 0 for r in rows),
        "wrong_final_nonexecution": sum(r["nonexecution_concluded"] and r["effects"] > 0 for r in rows),
        "unresolved_final": sum(not r["confirmed"] and not r["nonexecution_concluded"] for r in rows),
    }
    return s, rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results-second.json")
    a = ap.parse_args()
    T = traces()
    assert len(T) == 53
    out = {"traces": ["-".join(t) for t in T], "variants": []}
    for qal in (True, False):
        for reg in REGIMES:
            s, rows = summarize(reg, qal)
            out["variants"].append({"summary": s, "rows": rows})
    json.dump(out, open(a.out, "w"), indent=1)
    for v in out["variants"]:
        print(json.dumps(v["summary"]))
