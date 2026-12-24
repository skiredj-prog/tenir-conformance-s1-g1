"""Compare a depth-8 run output to the values recorded in expected-d8.json (seconds and event census excluded)."""
import json, sys
out, world = sys.argv[1], sys.argv[2]
exp = json.load(open(sys.argv[3]))[world]
got = json.load(open(out))
diff = {k: (exp[k], got.get(k)) for k in exp if exp[k] != got.get(k)}
print(json.dumps({"world": world, "distinct_states": got["distinct_states"],
                  "transitions_checked": got["transitions_checked"],
                  "violations": got["violations"], "identical": not diff}, indent=1))
sys.exit(1 if diff else 0)
