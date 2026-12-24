#!/usr/bin/env python3
"""Differential check of the two B2+Q implementations on the 53 E1 traces.

Exits non-zero unless:
  1. both implementations agree on all 159 rows (53 traces x 3 regimes), on six
     fields per row;
  2. both satisfy the observation-invariance property: in the false-negative
     regime the client cannot tell F2 from F1, so replacing every F2 by F1 must
     not change its conclusions;
  3. the pre-correction rule (`noexec = not applied`, which reads the target's
     hidden state) is caught by that property when injected as a mutant;
  4. the corrected first implementation differs from its archived 7 Dec outputs
     in exactly the six rows explained in README.md.
Writes compare_report.json next to this file.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = ("effects", "confirmed", "nonexecution_confirmed", "blocked", "queries", "false_status_returns")
REGIMES = {"ideal": "ideal", "none": "unavailable", "false_negative": "false_negative"}
EXPECTED_CHANGED = {"F2-F4", "F1-F2-F4", "F2-F1-F4", "F2-F2-F4", "F2-F3-F4", "F3-F2-F4"}


def load(name, path, source=None):
    spec = importlib.util.spec_from_loader(name, loader=None) if source else importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    if source:
        exec(compile(source, str(path), "exec"), mod.__dict__)
    else:
        spec.loader.exec_module(mod)
    return mod


first = load("b2q_first", HERE / "first" / "e1_b2q_status_query.py")
second = load("b2q_second", HERE / "second" / "b2q_second.py")


def row_first(mod, t, regime):
    x = mod.b2q(t, regime)
    return {k: int(x[k]) for k in FIELDS}


def row_second(t, regime):
    r = second.run(t, REGIMES[regime], True)
    return {"effects": r["effects"], "confirmed": int(r["confirmed"]),
            "nonexecution_confirmed": int(r["nonexecution_concluded"]), "blocked": r["blocked"],
            "queries": r["queries"], "false_status_returns": r["false_negative_answers"]}


def invariance_violations(rowfn):
    bad = []
    for t in second.traces():
        a, b = rowfn(t), rowfn(tuple("F1" if f == "F2" else f for f in t))
        if (a["confirmed"], a["nonexecution_confirmed"], a["queries"], a["blocked"]) != \
           (b["confirmed"], b["nonexecution_confirmed"], b["queries"], b["blocked"]):
            bad.append("-".join(t))
    return bad


traces = second.traces()
assert [tuple(t) for t in first.sequences()] and sorted(first.sequences(), key=lambda t: (len(t), t)) == traces
report = {"rows_compared": 0, "row_mismatches": []}
for t in traces:
    for regime in REGIMES:
        report["rows_compared"] += 1
        a, b = row_first(first, t, regime), row_second(t, regime)
        if a != b:
            report["row_mismatches"].append({"trace": "-".join(t), "regime": regime, "first": a, "second": b})

report["invariance_first"] = invariance_violations(lambda t: row_first(first, t, "false_negative"))
report["invariance_second"] = invariance_violations(lambda t: row_second(t, "false_negative"))

src = (HERE / "first" / "e1_b2q_status_query.py").read_text(encoding="utf-8")
assert src.count("noexec = not prior_unsettled") == 1
mutant = load("b2q_mutant", HERE / "first" / "mutant.py", src.replace("noexec = not prior_unsettled", "noexec = not applied"))
report["ground_truth_mutant_caught_by"] = invariance_violations(lambda t: row_first(mutant, t, "false_negative"))

before = {(r["sequence"], r["system"]): r for r in csv.DictReader(open(HERE / "first" / "before" / "b2q_per_sequence.csv"))}
changed = sorted({seq for (seq, regime), r in before.items()
                  if {k: int(r[k]) for k in FIELDS} != row_first(first, tuple(seq.split("-")), regime)})
report["rows_changed_by_correction"] = changed

summary = {r["system"]: r for r in json.loads((HERE / "first" / "b2q_results.json").read_text())["results"]}
fn = summary["B2Q (false-negative query, retained dedup)"]
report["principal_false_negative"] = {k: fn[k] for k in ("false_final_nonexecution_claims", "correct_single_effect_sequences",
                                                          "false_status_returns_total", "sequences_with_false_status", "duplicate_effects")}

checks = {
    "159_rows_agree": report["rows_compared"] == 159 and not report["row_mismatches"],
    "first_observation_only": not report["invariance_first"],
    "second_observation_only": not report["invariance_second"],
    "ground_truth_mutant_caught": len(report["ground_truth_mutant_caught_by"]) > 0,
    "correction_changes_exactly_six_rows": set(changed) == EXPECTED_CHANGED,
    "principal_is_25": fn["false_final_nonexecution_claims"] == 25 and fn["correct_single_effect_sequences"] == 13,
}
report["checks"] = checks
(HERE / "compare_report.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
for k, v in checks.items():
    print("PASS" if v else "FAIL", k)
sys.exit(0 if all(checks.values()) else 1)
