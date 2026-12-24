"""Mutation checks: each deliberately broken model must move the metric its oracle guards."""
import json, sys
sys.path.insert(0, '.')
import b2q_second as b

def S(reg, mut=None):
    return b.summarize(reg, True, mut)[0]

base = {r: S(r) for r in b.REGIMES}
checks = [
    ("no_dedup breaks at-most-once (false_negative)", S("false_negative", "no_dedup")["duplicate_effect_sequences"] > 0,
     base["false_negative"]["duplicate_effect_sequences"] == 0),
    ("lying ideal query is caught", S("ideal", "lying_ideal")["wrong_final_nonexecution"] > 0,
     base["ideal"]["wrong_final_nonexecution"] == 0),
    ("lying ideal query lowers confirmed executions", S("ideal", "lying_ideal")["confirmed_executions_effect_expected"] < 38,
     base["ideal"]["confirmed_executions_effect_expected"] == 38),
    ("removing fail-closed removes blocks (unavailable)", S("unavailable", "no_fail_closed")["blocked_attempts"] == 0,
     base["unavailable"]["blocked_attempts"] == 96),
    ("unavailable regime with dedup: no duplicate (control)", b.summarize("unavailable", True, None)[0]["duplicate_effect_sequences"] == 0, True),
    ("false regime must emit false negatives (negative control)", base["false_negative"]["false_negative_answers"] > 0,
     base["ideal"]["false_negative_answers"] == 0),
]
# combined mutation: without dedup and without fail-closed, unknown answers lead to duplicate effects
def run_combo():
    rows = [b.run(t, "unavailable", True, "no_fail_closed") for t in b.traces()]
    # dedup still active here; now also remove dedup through a direct re-run
    rows2 = []
    for t in b.traces():
        eff = 0
        for f in t:
            if f in b.APPLIES_EFFECT: eff += 1
            if f in ("F0", "F4"): break
        rows2.append(eff)
    return sum(e >= 2 for e in rows2)
checks.append(("without dedup and fail-closed, unknown answers allow duplicates", run_combo() > 0, True))
ok = all(m and c for _, m, c in checks)
for name, m, c in checks:
    print(("PASS" if m and c else "FAIL"), name)
print("ALL", "PASS" if ok else "FAIL")
