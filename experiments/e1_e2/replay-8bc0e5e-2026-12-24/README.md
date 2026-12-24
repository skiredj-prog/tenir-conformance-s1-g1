# E2 replay on 8bc0e5e, 24 December 2026

This directory replays campaign A of E2 at depth 8, across the four worlds, on membrane revision `8bc0e5e`. Campaign A uses the original alphabet, with caller nonces and Ed25519 attestations signed by K1.

The scripts are copied unchanged from the replay of 15 November: `reg-conformance/manuscript/evidence/v7.2/replay-2026-11-15/scripts/`.

`expected-d8.json` records the values obtained on 24 December, in a cloud run by Claude, an AI. The settings were Python 3.13.18 and `PYTHONHASHSEED=0`. Workflow `e2-8bc0e5e-replay.yml` replays that run on GitHub and compares each field, excluding duration and event census.

`probe_retry.py` is a targeted probe. A1 is declared FAILED with a signed attestation and `retry_eligible=False`; the probe then checks whether A2 is admitted.

This does not cover campaign B (the `retry_eligible=False` extension of the alphabet), which is not in this repository. It is a bounded exploration at depth 8, not a proof.
