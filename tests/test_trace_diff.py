import unittest
from orchestrator.models import StepTrace
from orchestrator.trace_diff import diff_traces


class TestTraceDiff(unittest.TestCase):
    def test_detect_status_change(self) -> None:
        expected = [StepTrace(1, "EVT-001", None, "ok", False)]
        actual = [StepTrace(1, "EVT-0001", "timeout", "retried", False)]
        diffs = diff_traces(expected, actual)
        self.assertEqual(len(diffs), 1)


if __name__ == "__main__":
    unittest.main()
