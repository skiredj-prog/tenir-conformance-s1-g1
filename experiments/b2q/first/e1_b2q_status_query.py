#!/usr/bin/env python3
"""E1+B2Q: independent, stand-alone model-level baseline extension.

Source alignment:
  The sequence generator and B1/B2 baseline behaviour are transcribed from
  skiredj-prog/tenir-conformance-s1-g1
  experiments/e1_e2/e1_baseline.py at d42499bc8685c03612893d711598fe641ab31d44
  Git blob SHA: 9ee71aadc128fb13a75f817f879d0e853ffb0ce9.

B2Q (new): B2 (reused target idempotency key) PLUS a strongly consistent,
truthful, authorized terminal-state query keyed to the logical operation,
issued after each no-response outcome. The status query is a MODEL ORACLE:
  - COMMITTED iff target effect has occurred (incl. dedup retries)
  - NON_EXECUTED iff no effect and no unsettled in-flight request exists
    (the model assumes settlement of each fault before query)
  - UNKNOWN when configured to be unavailable: do not infer non-execution.

B2Q is a constructive fairer baseline testing an idealized evidence channel,
not an empirical measurement of a deployed external status API or a claimed
superiority of the TENIR membrane. No statistics/probabilities are inferred.

No imports of the membrane runtime are used for B2Q; these are fault-model
calculations, not an end-to-end conformance test.
"""
from __future__ import annotations
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

FAULTS = ('F0', 'F1', 'F2', 'F3', 'F4')
NO_RESPONSE = frozenset(('F1', 'F2', 'F3'))
EFFECT = {'F0': 1, 'F1': 0, 'F2': 1, 'F3': 0, 'F4': 0}
MAX_ATTEMPTS = 3

def sequences():
    out = []
    def rec(prefix):
        if prefix and (prefix[-1] not in NO_RESPONSE or len(prefix) == MAX_ATTEMPTS):
            out.append(tuple(prefix))
            return
        for f in FAULTS:
            rec(prefix + (f,))
    rec(())
    return out

# Independent transcription of original baselines (the original KernelBridge's
# fixed OK inputs are all admissible; scores are not under test in this section).
def b1(seq):
    effects = 0
    confirmed = False
    noexec = False
    unresolved = False
    for f in seq:
        effects += EFFECT[f]
        if f in NO_RESPONSE: unresolved = True
        if f == 'F0': confirmed, noexec = True, False
        elif f == 'F4': noexec = not unresolved
    return {'effects': effects, 'confirmed': confirmed, 'nonexecution_confirmed': noexec, 'blocked': 0, 'queries': 0, 'false_status_returns': 0}

def b2(seq):
    effects = 0
    confirmed = False
    noexec = False
    unresolved = False
    applied = False
    for f in seq:
        if EFFECT[f] and not applied:
            effects += 1
            applied = True
        if f in NO_RESPONSE: unresolved = True
        if f == 'F0': confirmed, noexec = True, False
        elif f == 'F4': noexec = not unresolved
    return {'effects': effects, 'confirmed': confirmed, 'nonexecution_confirmed': noexec, 'blocked': 0, 'queries': 0, 'false_status_returns': 0}

def b2q(seq, query_mode='ideal'):
    """B2+Q; deterministic information-availability stress cases.

    ideal : every query returns target's terminal status truthfully.
    none  : all queries UNKNOWN; fail closed against fresh dispatch attempts.
    false_negative : every positive status query incorrectly says NON_EXECUTED.

    With 'none', a subsequent attempt is blocked once evidence is
    UNKNOWN. That is a declared model choice; conventional B2 could keep
    retrying safely *if* the target dedup assumption holds, but this would
    weaken any affirmative non-execution claim.
    """
    assert query_mode in ('ideal', 'none', 'false_negative')
    applied = False
    effects = 0
    confirmed = False
    noexec = False
    unresolved = False
    blocked = 0
    queries = 0
    false_status_returns = 0
    responded = False
    # Client-side knowledge only: an earlier no-response attempt stays unsettled
    # until a status answer settles it. The client never reads `applied`, which
    # is the target's hidden state (correction of 7 Dec 2026, see README).
    prior_unsettled = False
    for f in seq:
        if unresolved:
            blocked += 1
            continue
        if EFFECT[f] and not applied:
            effects += 1
            applied = True
        if f == 'F0':
            confirmed, noexec, responded = True, False, True
            break
        if f == 'F4':
            # A rejection of the current attempt establishes operation-level
            # non-execution only if every earlier attempt has been settled by
            # an answer the client received. Literal E1 trace semantics.
            noexec = not prior_unsettled
            responded = True
            break
        assert f in NO_RESPONSE
        prior_unsettled = True
        queries += 1
        can_query = query_mode in ('ideal', 'false_negative')
        if not can_query:
            unresolved = True
            noexec = False
            continue
        if applied and query_mode == 'false_negative':
            # Adversarial epistemic fault; B2 key still prevents duplicate
            # effects on later dispatches, but this response lies.
            false_status_returns += 1
            noexec = True
            prior_unsettled = False          # the client believes the answer
            continue
        if applied:
            confirmed, noexec, responded = True, False, True
            break
        else:
            # Strongly consistent and settled non-execution observation
            noexec = True
            prior_unsettled = False
            # Subsequent fresh attempt may be made as long as prior negative
            # result is authoritative; shared key remains in use.
    return {'effects': effects, 'confirmed': confirmed,
            'nonexecution_confirmed': noexec, 'blocked': blocked,
            'queries': queries, 'false_status_returns': false_status_returns}

def metrics(name, fn, seqs):
    observed = [fn(seq) for seq in seqs]
    assert len(observed) == len(seqs) == 53
    none_expected = [not any(EFFECT[f] for f in seq) for seq in seqs]
    one_expected = [any(EFFECT[f] for f in seq) for seq in seqs]
    return {
        'system': name, 'sequences': len(seqs),
        'duplicate_effects': sum(x['effects'] >= 2 for x in observed),
        'exactly_one_effect': sum(x['effects'] == 1 for x in observed),
        'zero_effects': sum(x['effects'] == 0 for x in observed),
        'client_confirmed_success': sum(x['confirmed'] for x in observed),
        'correct_no_effect_sequences': sum(e and x['effects'] == 0 and x['nonexecution_confirmed'] for e,x in zip(none_expected,observed)),
        'no_effect_expected_sequences': sum(none_expected),
        'correct_single_effect_sequences': sum(e and x['effects'] == 1 and x['confirmed'] for e,x in zip(one_expected,observed)),
        'effect_expected_sequences': sum(one_expected),
        'blocked_retry_attempts': sum(x['blocked'] for x in observed),
        'sequences_with_at_least_one_block': sum(x['blocked'] > 0 for x in observed),
        'status_queries_total': sum(x['queries'] for x in observed),
        'false_final_nonexecution_claims': sum(x['nonexecution_confirmed'] and x['effects'] > 0 for x in observed),
        'false_status_returns_total': sum(x['false_status_returns'] for x in observed),
        'sequences_with_false_status': sum(x['false_status_returns'] > 0 for x in observed),
        'sequences_with_status_query': sum(x['queries'] > 0 for x in observed),
    }

def main():
    seqs = sequences()
    assert len(seqs) == 53
    assert sum(not any(EFFECT[f] for f in s) for s in seqs) == 15
    assert sum(any(EFFECT[f] for f in s) for s in seqs) == 38
    res = [metrics('B1 original-model stateless',b1,seqs),
           metrics('B2 original-model idempotency',b2,seqs),
           metrics('B2Q reused key + strong status query (ideal)',lambda s:b2q(s,'ideal'),seqs),
           metrics('B2Q (all status queries unavailable, fail closed)',lambda s:b2q(s,'none'),seqs),
           metrics('B2Q (false-negative query, retained dedup)',lambda s:b2q(s,'false_negative'),seqs)]
    ref = {
       'B1': (14,24,15,13,1,7,0),
       'B2': (0,38,15,13,1,13,0),
    }
    keys=['duplicate_effects','exactly_one_effect','zero_effects','client_confirmed_success','correct_no_effect_sequences','correct_single_effect_sequences','blocked_retry_attempts']
    for r,key in zip(res,('B1','B2')):
        got=tuple(r[k] for k in keys)
        assert got == ref[key], (key,got,ref[key])
    # Strong query must match M1 *reported outcome metrics* but this does not
    # constitute a fresh runtime replay of M1.
    b2qideal=res[2]
    assert (b2qideal['duplicate_effects'],b2qideal['exactly_one_effect'],b2qideal['zero_effects'],b2qideal['client_confirmed_success'],b2qideal['correct_no_effect_sequences'],b2qideal['correct_single_effect_sequences'],b2qideal['blocked_retry_attempts'])==(0,38,15,38,15,38,0)
    output=Path(__file__).resolve().parent
    (output/'b2q_results.json').write_text(json.dumps({'scope':'standalone 53-sequence model extension; B1/B2 validation matches published E1 baseline','source':{'repo':'skiredj-prog/tenir-conformance-s1-g1','commit':'d42499bc8685c03612893d711598fe641ab31d44','E1_blob_SHA':'9ee71aadc128fb13a75f817f879d0e853ffb0ce9'},'results':res},indent=2)+'\n',encoding='utf-8')
    with (output/'b2q_per_sequence.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f)
        w.writerow(['sequence','expected_class','system','effects','confirmed','nonexecution_confirmed','blocked','queries','false_status_returns'])
        for s in seqs:
            for mode in ('ideal','none','false_negative'):
                x=b2q(s,mode)
                w.writerow(['-'.join(s),'effect' if any(EFFECT[f] for f in s) else 'no-effect',mode,x['effects'],int(x['confirmed']),int(x['nonexecution_confirmed']),x['blocked'],x['queries'],x['false_status_returns']])
    print(json.dumps(res,indent=2))

if __name__=='__main__': main()
