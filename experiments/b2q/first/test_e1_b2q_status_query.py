#!/usr/bin/env python3
"""Repeatable checks for the E1/B2Q model-level science extension."""
import unittest
from e1_b2q_status_query import sequences, b1, b2, b2q, metrics, EFFECT

class E1B2QTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.s = sequences()
    def test_sequence_universe(self):
        self.assertEqual(len(self.s),53)
        self.assertEqual(sum(not any(EFFECT[f] for f in s) for s in self.s),15)
        self.assertEqual(sum(any(EFFECT[f] for f in s) for s in self.s),38)
    def test_original_b1(self):
        r=metrics('B1',b1,self.s)
        self.assertEqual(tuple(r[k] for k in ['duplicate_effects','exactly_one_effect','zero_effects','client_confirmed_success','correct_no_effect_sequences','correct_single_effect_sequences']),(14,24,15,13,1,7))
    def test_original_b2(self):
        r=metrics('B2',b2,self.s)
        self.assertEqual(tuple(r[k] for k in ['duplicate_effects','exactly_one_effect','zero_effects','client_confirmed_success','correct_no_effect_sequences','correct_single_effect_sequences']),(0,38,15,13,1,13))
    def test_ideal_B2Q(self):
        r=metrics('B2Q ideal',lambda s:b2q(s,'ideal'),self.s)
        self.assertEqual(tuple(r[k] for k in ['duplicate_effects','exactly_one_effect','zero_effects','client_confirmed_success','correct_no_effect_sequences','correct_single_effect_sequences','blocked_retry_attempts','status_queries_total']),(0,38,15,38,15,38,0,93))
        for s in self.s:
            x=b2q(s,'ideal')
            self.assertFalse(x['nonexecution_confirmed'] and x['effects']>0,s)
    def test_unavailable_fail_closed(self):
        r=metrics('B2Q unavailable',lambda s:b2q(s,'none'),self.s)
        self.assertEqual((r['blocked_retry_attempts'],r['sequences_with_at_least_one_block'],r['correct_single_effect_sequences']),(96,51,1))
    def test_false_negative_but_target_dedup(self):
        r=metrics('B2Q false negatives',lambda s:b2q(s,'false_negative'),self.s)
        self.assertEqual((r['duplicate_effects'],r['false_status_returns_total'],r['sequences_with_false_status'],r['false_final_nonexecution_claims']),(0,61,31,25))
        self.assertGreater(sum(b2q(s,'false_negative')['nonexecution_confirmed'] and b2q(s,'false_negative')['effects']>0 for s in self.s),0)
    def test_client_uses_observations_only(self):
        # In the false-negative regime the client cannot tell F2 from F1: both give
        # no response and every query answers NON_EXECUTED. Its conclusions must
        # therefore not change when every F2 is replaced by F1.
        for s in self.s:
            a=b2q(s,'false_negative'); b=b2q(tuple('F1' if f=='F2' else f for f in s),'false_negative')
            self.assertEqual((a['confirmed'],a['nonexecution_confirmed'],a['queries'],a['blocked']),
                             (b['confirmed'],b['nonexecution_confirmed'],b['queries'],b['blocked']),s)
    def test_example_paths(self):
        self.assertEqual(b2q(('F2','F0'),'ideal')['effects'],1)
        self.assertTrue(b2q(('F2','F0'),'ideal')['confirmed'])
        self.assertEqual(b2q(('F2','F0'),'false_negative')['effects'],1)
        self.assertGreater(b2q(('F2','F0'),'false_negative')['false_status_returns'],0)
        self.assertEqual(b2q(('F1','F0'),'none')['blocked'],1)

if __name__=='__main__':unittest.main(verbosity=2)
