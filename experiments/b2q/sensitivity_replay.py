#!/usr/bin/env python3
"""Sensitivity analysis: stored-result replay, applied to B2 and B2+Q alike.

The principal E1 results use literal trace semantics: every outcome in a trace
is what the client observes, including a rejection (F4) after an earlier
attempt already produced the effect. Some idempotent targets instead replay
the stored result of the key's first execution, so once the effect exists a
later attempt that reaches the target is answered with success rather than
rejected. Here that reading is modelled by rewriting every F4 that follows an
effect into F0, then scoring B2 and both B2+Q implementations on the rewritten
traces with the unchanged 15/38 denominators.

This is a sensitivity analysis only. It changes the published B2 baseline,
so it cannot replace the principal figures. Writes sensitivity_report.json
next to this file; exits non-zero if the two B2+Q implementations disagree or
the figures differ from those stated in README.md.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


first = load("b2q_first", HERE / "first" / "e1_b2q_status_query.py")
second = load("b2q_second", HERE / "second" / "b2q_second.py")
REGIMES = {"ideal": "ideal", "none": "unavailable", "false_negative": "false_negative"}


def replay(trace):
    out, applied = [], False
    for f in trace:
        if f == "F4" and applied:
            f = "F0"
        applied = applied or f in ("F0", "F2")
        out.append(f)
    return tuple(out)


def second_fn(regime):
    def fn(t):
        r = second.run(t, REGIMES[regime], True)
        return {"effects": r["effects"], "confirmed": r["confirmed"],
                "nonexecution_confirmed": r["nonexecution_concluded"], "blocked": r["blocked"],
                "queries": r["queries"], "false_status_returns": r["false_negative_answers"]}
    return fn


KEYS = ("duplicate_effects", "correct_no_effect_sequences", "correct_single_effect_sequences",
        "blocked_retry_attempts", "status_queries_total", "false_final_nonexecution_claims")
traces = [tuple(t) for t in first.sequences()]
rewritten = [replay(t) for t in traces]
changed = sorted("-".join(t) for t, r in zip(traces, rewritten) if t != r)

report = {"semantics": "stored-result replay: F4 after an effect is observed as F0",
          "rewritten_traces": changed, "literal": {}, "replay": {}, "disagreements": []}
for label, seqs in (("literal", traces), ("replay", rewritten)):
    m = first.metrics("B2", first.b2, seqs)
    report[label]["B2"] = {k: m[k] for k in KEYS}
    for regime in REGIMES:
        a = first.metrics(regime, lambda s, r=regime: first.b2q(s, r), seqs)
        b = first.metrics(regime, second_fn(regime), seqs)
        a, b = ({k: x[k] for k in KEYS} for x in (a, b))
        if a != b:
            report["disagreements"].append({"semantics": label, "regime": regime, "first": a, "second": b})
        report[label][f"B2Q_{regime}"] = a

expected = {
    ("literal", "B2", "correct_single_effect_sequences"): 13,
    ("replay", "B2", "correct_single_effect_sequences"): 19,
    ("literal", "B2Q_false_negative", "false_final_nonexecution_claims"): 25,
    ("literal", "B2Q_false_negative", "correct_single_effect_sequences"): 13,
    ("replay", "B2Q_false_negative", "false_final_nonexecution_claims"): 19,
    ("replay", "B2Q_false_negative", "correct_single_effect_sequences"): 19,
    ("replay", "B2Q_ideal", "correct_single_effect_sequences"): 38,
    ("replay", "B2Q_ideal", "correct_no_effect_sequences"): 15,
}
report["expected_mismatches"] = [f"{s}/{sysname}/{k}: {report[s][sysname][k]} != {v}"
                                 for (s, sysname, k), v in expected.items() if report[s][sysname][k] != v]
if len(changed) != 6:
    report["expected_mismatches"].append(f"rewritten traces: {len(changed)} != 6")

(HERE / "sensitivity_report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
for label in ("literal", "replay"):
    for sysname, m in report[label].items():
        print(f"{label:7s} {sysname:19s} dup={m['duplicate_effects']} noexec={m['correct_no_effect_sequences']}/15 "
              f"confirmed={m['correct_single_effect_sequences']}/38 blocked={m['blocked_retry_attempts']} "
              f"wrong_noexec={m['false_final_nonexecution_claims']}")
ok = not report["disagreements"] and not report["expected_mismatches"]
print("PASS" if ok else f"FAIL {report['disagreements']} {report['expected_mismatches']}")
sys.exit(0 if ok else 1)
