#!/usr/bin/env python3
"""Second, structurally different author-written cross-check of B2Q counts.

Does not import e1_b2q_status_query.py. Derives outcomes directly from each
fault trace and its first position with an applied effect. Independent code
within the same author's environment does NOT equal independent validation.
"""
import itertools
import json
F=('F0','F1','F2','F3','F4');N={'F1','F2','F3'}
seq=[]
for n in (1,2,3):
    for t in itertools.product(F, repeat=n):
        if all(x in N for x in t[:-1]) and (n==3 or t[-1] not in N):seq.append(t)
assert len(seq)==53
assert sum('F0' not in t and 'F2' not in t for t in seq)==15
# Under ideal status evidence, the first F0 (receipt) or F2 (status query)
# confirms the effect; otherwise terminal F4 or a terminal no-response
# with an authoritative NON_EXECUTED response confirms non-execution.
queries=0
for t in seq:
    for f in t:
        if f in N:queries+=1
        if f in {'F0','F2','F4'}:break
# If all queries return UNKNOWN, further attempts are not admitted.
blocked=sum(max(len(t)-1,0) for t in seq)
# If every query following an effect lies, every F2 fault produces one
# false-negative statement (F0 terminates the trace; F4 is also terminal).
false_negatives=sum(sum(f in N for f in t[t.index('F2'):]) for t in seq if 'F2' in t)
false_sequences=sum('F2' in t for t in seq)
# In this regime every earlier attempt is (falsely) settled by NON_EXECUTED, so the
# client concludes non-execution unless the trace ends with a delivered success
# (F0). A final rejection (F4) does not tell the client that an earlier attempt
# applied the effect (correction of 7 Dec 2026: the rule no longer reads hidden state).
final_false=sum('F2' in t and t[-1] != 'F0' for t in seq)
result={'n_sequences':len(seq),'status_queries_ideal':queries,'blocked_retries_queries_unavailable':blocked,'false_negative_query_replies':false_negatives,'sequences_with_false_negative':false_sequences,'false_final_nonexecution_claims':final_false}
assert result == {'n_sequences':53,'status_queries_ideal':93,'blocked_retries_queries_unavailable':96,'false_negative_query_replies':61,'sequences_with_false_negative':31,'false_final_nonexecution_claims':25},result
print(json.dumps(result,indent=2))
