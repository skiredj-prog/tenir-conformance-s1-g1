# Documentation index

This index classifies every document of this repository. No document is moved:
each one stays at its path, and this page says what it is. Nothing here is a
validation of production REG.

## Current

| Document | What it covers |
| --- | --- |
| [README](../README.md) | What the harness is, and the S11 scope and limits |
| [G1 harness](../G1_README.md) | The S1 G1 executable harness and its epistemic status |
| [Scientific status](../STATUS.md) | What the package establishes, by scenario and commit |
| [Reference challenge](../REFERENCE_CHALLENGE.md) | Phase 1 complete at laboratory scope; phase 2 proposed, not started |
| [Experiments](../experiments/README.md) | Index of the experiments |
| [E1 / E2 baseline comparison](../experiments/e1_e2/README.md) and [E2 baselines](../experiments/e1_e2/E2_BASELINES.md) | Baseline comparison and bounded exploration |
| [Membrane note](../src/tenir_conformance/membrane/README.md) | `declare_failed()` is reserved for an external adjudicator |

## Scenarios

| Scenario | Document |
| --- | --- |
| G0 S1 · evidence lost after commit | [G0_S1_Evidence_Lost_After_Commit.md](../G0_S1_Evidence_Lost_After_Commit.md) |
| G0 S2 · qualification timeout | [G0_S2_Qualification_Timeout.md](../G0_S2_Qualification_Timeout.md) |
| G0 S3 · duplicate request | [G0_S3_Duplicate_Request.md](../G0_S3_Duplicate_Request.md) |
| G0 S4 · stale receipt | [G0_S4_Stale_Receipt.md](../G0_S4_Stale_Receipt.md) |
| G0 S5 · contradictory evidence | [scenarios/G0_S5_CONTRADICTORY_EVIDENCE.md](../scenarios/G0_S5_CONTRADICTORY_EVIDENCE.md) |
| G0 S6 · successful reconciliation | [scenarios/G0_S6_SUCCESSFUL_RECONCILIATION.md](../scenarios/G0_S6_SUCCESSFUL_RECONCILIATION.md) |
| G0 S7 · forged non-execution | [scenarios/G0_S7_FORGED_NON_EXECUTION_ATTESTATION.md](../scenarios/G0_S7_FORGED_NON_EXECUTION_ATTESTATION.md) |
| G0 S8 · concurrent admission | [scenarios/G0_S8_CONCURRENT_ADMISSION.md](../scenarios/G0_S8_CONCURRENT_ADMISSION.md) |
| G0 S10 · TAU scope boundary | [scenarios/G0_S10_TAU_SCOPE_BOUNDARY.md](../scenarios/G0_S10_TAU_SCOPE_BOUNDARY.md) |
| G0 S11 · transition as governed object | [scenarios/G0_S11_TRANSITION_OBJECT.md](../scenarios/G0_S11_TRANSITION_OBJECT.md) |

S1 to S4 sit at the root and S5 onwards in `scenarios/`. They are left where they are, so that existing links keep working.

## Historical

| Document | Record of |
| --- | --- |
| [S7 CI evidence](../S7_CI_EVIDENCE.md) | The CI run that validated S7 (PR #7) |
| [S8 CI evidence](../S8_CI_EVIDENCE.md) | The CI run that validated S8 |
| [Milestone H4](../hypothesis_lab/milestones/H4_MILESTONE_3a11679.md) | Signature validity is not standing, frozen at `3a11679` |
| [Milestone S8](../hypothesis_lab/milestones/S8_MILESTONE_bd78c83.md) | Concurrent admission, bounded scope, at `bd78c83` |
| [S1 real-subject result](../experiments/real_tenir/RESULT.md) | One run of S1 against a real TENIR subject |
| [E1 results](../experiments/e1_e2/e1_results.txt) | Raw E1 output |
| [Branch cleanup](../Branches.md) (FR) | Branches archived by tag on 2026-11-15 |

`scripts/membrane_parts/part0.txt` to `part2.txt` are inputs of `scripts/assemble_membrane.sh`, not documents.
