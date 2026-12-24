# E2 replay on 8bc0e5e, 24 December 2026

This directory replays campaign A of E2 at depth 8, across the four worlds, on membrane revision `8bc0e5e`. Campaign A uses the original alphabet, with caller nonces and Ed25519 attestations signed by K1.

The scripts are copied unchanged from the replay of 15 November: `reg-conformance/manuscript/evidence/v7.2/replay-2026-11-15/scripts/`.

`expected-d8.json` records the values obtained on 24 December, in a cloud run by Claude, an AI. The settings were Python 3.13.18 and `PYTHONHASHSEED=0`. Workflow `e2-8bc0e5e-replay.yml` replays that run on GitHub and compares each field, excluding duration and event census.

`probe_retry.py` is a targeted probe. A1 is declared FAILED with a signed attestation and `retry_eligible=False`; the probe then checks whether A2 is admitted.

This does not cover campaign B (the `retry_eligible=False` extension of the alphabet), which is not in this repository. It is a bounded exploration at depth 8, not a proof.

## Campaign B, unique violating states, minimal traces (added 24 December 2026)

- `e2_explore_campaign_b.py` is `e2_explore_adapted.py` with one more event per attempt: `declare_failed(A*,qualified=True,retry_eligible=False)`. This is a reconstruction. The original campaign B explorer is not in this repository. `claimed-campaign-b-d8.json` holds the counts reported for campaign B. CI passes only if the reconstruction reproduces those counts exactly.
- `e2_instrument_v2.py` is `e2_instrument.py` with one addition, `unique_violating_states`: the number of distinct state keys reached by a violating transition. Every other field is unchanged. At depth 6 on `honest`, campaign A gives output identical to v1.
- `minimal_traces.py` enumerates every event sequence up to length 3, without state deduplication. It lists every distinct violating trace of minimal length.
