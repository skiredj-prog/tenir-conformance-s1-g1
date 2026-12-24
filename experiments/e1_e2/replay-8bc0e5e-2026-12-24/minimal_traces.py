"""Exhaustive enumeration, without state deduplication, of every event sequence up to a length bound.
Reports, per invariant, the minimal violating length and every distinct violating trace of that length.
Same events, membrane construction and checks as e2_instrument.py.
Usage: python minimal_traces.py <explorer.py> <world> <max_len>"""
import sys, copy, json, importlib.util, collections
path, world, max_len = sys.argv[1], sys.argv[2], int(sys.argv[3])
spec = importlib.util.spec_from_file_location("e2x", path)
X = importlib.util.module_from_spec(spec); spec.loader.exec_module(X)
from tenir_conformance.membrane import FakeClock, Membrane
from tenir_conformance.membrane.kernel_bridge import KernelBridge
events = X.build_events(world)
bridge = KernelBridge()
m0 = Membrane(bridge, clock=FakeClock(now_ms=X.T0), tau_k_ms=X.TAU,
              conflict_sensitive_properties={"exposure"},
              quarantine_release_authorizer=lambda p, l: True)
w0 = X.World()
found = collections.defaultdict(list)   # inv -> traces (only the first length at which inv appears)
min_len = {}
sequences = 0
frontier = [(m0, w0, ())]
for length in range(1, max_len + 1):
    nxt = []
    for m, w, trace in frontier:
        for label, fn in events:
            if label.startswith("advance") and w.advances >= X.MAX_ADVANCES:
                continue
            m2 = copy.deepcopy(m, memo={id(bridge): bridge}); m2.events = []
            w2 = copy.deepcopy(w)
            before = X.snapshot(m2, w2)
            try:
                dispatch = fn(m2, w2)
            except Exception:
                dispatch = label.startswith(("process", "admit", "retry"))
            sequences += 1
            t = trace + (label,)
            for inv, msg in X.check(label, dispatch, m2, w2, before):
                if min_len.setdefault(inv, length) == length:
                    found[inv].append(list(t))
            nxt.append((m2, w2, t))
    frontier = nxt
out = {"world": world, "max_len": max_len, "events_in_alphabet": len(events), "sequences_checked": sequences,
       "minimal_violations": {inv: {"length": min_len[inv], "distinct_traces": len(v), "traces": v} for inv, v in found.items()}}
print(json.dumps(out, indent=1))
