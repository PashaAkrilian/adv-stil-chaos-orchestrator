import unittest
from orchestrator.fault_scheduler import FaultScheduler
from orchestrator.models import FaultEvent


class TestScheduler(unittest.TestCase):
    def test_determinstic_schedule(self) -> None:
        faults = [FaultEvent(2, "timeout", "coord"), FaultEvent(4, "sigterm_mid_flush", "flush")]
        s1 = FaultScheduler(77, faults)
        s2 = FaultScheduler(77, faults)
        self.assertEqual(s1.faults_for_step(2), s2.faults_for_step(2))
        self.assertEqual([s1.jitter_ms() for _ in range(10)], [s2.jitter_ms() for _ in range(10)])


if __name__ == "__main__":
    unittest.main()
