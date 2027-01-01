import tempfile
import unittest
from pathlib import Path

from orchestrator.junit_exporter import write_reports
from orchestrator.models import InvariantViolation, RunReport
from orchestrator.runner import load_scenario, run_scenario


class TestRunnerFixes(unittest.TestCase):
    def test_duplicate_event_is_deduplicated(self) -> None:
        report = run_scenario(load_scenario(Path("scenarios/duplicate_storm_timeout.json")), "sim")
        step4 = report.traces[3]
        self.assertEqual((step4.fault_injected, step4.detail), ("duplicate_event", "deduplicated"))
        self.assertEqual(report.duplicate_commits, 0)
        self.assertTrue(report.passed)

    def test_failed_report_writes_junit(self) -> None:
        report = RunReport("x", 1, "sim", False, 1, 0, 0, 1,
                           violations=[InvariantViolation("LOCK_LEAK", "held")])
        with tempfile.TemporaryDirectory() as d:
            _, xml_path = write_reports(report, Path(d))
            self.assertIn("LOCK_LEAK", xml_path.read_text())


if __name__ == "__main__":
    unittest.main()
