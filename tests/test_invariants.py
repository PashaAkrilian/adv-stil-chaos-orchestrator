import unittest
from orchestrator.invariants import evaluate_invariants 
from orchestrator.models import InvariantPolicy, StepTrace 


class TestInvariants(unittest.TestCase):
    def test_detect_lock_leak_and_silent_drop(self) -> None:
        policy = InvariantPolicy(max_silent_drops=0, allow_lock_leak=False, require_idempotent=True)
        traces = [StepTrace(1, "EVT-0001", None, "aborted", True, "stuck")]
        violations = evaluate_invariants(policy, traces, silent_drops=1, duplicate_commits=1)
        codes = {v.code for v in violations}
        self.assertEqual(codes, {"LOCK_LEAK", "SILENT_DROP_EXCEEDED", "DUPLICATE_COMMIT"})


if __name__ == "__main__":
    unittest.main()
