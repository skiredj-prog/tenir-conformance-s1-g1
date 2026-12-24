"""After a verified signed FAILED on A1 with retry_eligible=False, is A2 admitted?"""
import sys, json, inspect
from tenir_conformance.membrane.membrane import FakeClock, Membrane, AttemptState
from tenir_conformance.membrane.kernel_bridge import KernelBridge
from s7_helpers import sign_attestation
P = {"P": 0.5, "V": 0.5, "K": 1.0, "option_space": 1.0}
sig = inspect.signature(Membrane.declare_failed)
out = {"declare_failed_retry_eligible_default": str(sig.parameters["retry_eligible"].default) if "retry_eligible" in sig.parameters else "absent"}
for flag in (False, True):
    for path in ("admit_await", "process_transaction"):
        m = Membrane(KernelBridge(), clock=FakeClock(now_ms=1_000_000), tau_k_ms=5000)
        m.process_transaction(nonce="n-A1", lei="L", attempt_id="A1", payload=P, request_lost=True)
        m.declare_failed(attempt_id="A1", evidence_qualified=True, retry_eligible=flag, reason="PROOF_NON_EXECUTION",
                         attestation=sign_attestation(attestation_id="AT-A1", attempt_id="A1", lei="L", nonce="n-A1"))
        a1 = m.attempts["A1"]
        r = {"A1_state": a1.state.value, "A1_retry_eligible": a1.retry_eligible}
        try:
            if path == "admit_await":
                res = m.admit_and_await_qualification(lei="L", attempt_id="A2", payload=P, apply_effect=True, nonce="n-A2")
            else:
                res = m.process_transaction(nonce="n-A2", lei="L", attempt_id="A2", payload=P)
            r["result"] = str(getattr(res, "client_state", res))[:80]
        except Exception as e:
            r["result"] = f"{type(e).__name__}: {e}"[:120]
        r["A2_registered"] = "A2" in m.attempts
        r["A2_state"] = m.attempts["A2"].state.value if "A2" in m.attempts else None
        out[f"retry_eligible={flag} / {path}"] = r
print(json.dumps(out, indent=1))
