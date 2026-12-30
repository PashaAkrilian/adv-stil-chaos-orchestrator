from __future__ import annotations

import subprocess
from orchestrator.fault_scheduler import FaultScheduler
from orchestrator.models import Scenario, StepTrace

class JetsonSshHook:
    """Safe HTIL hook targeting Jetson Nano (dry-run by default)."""
    
    def __init__(self, host: str = "jetson@nano", dry_run: bool = True, timeout_s: int = 5) -> None:
        self.host = host
        self.dry_run = dry_run
        self.timeout_s = timeout_s

    def execute(
        self, scenario: Scenario, scheduler: FaultScheduler
    ) -> tuple[list[StepTrace], int, int, int]:
        traces: list[StepTrace] = []
        for step in range(1, scenario.steps + 1):
            event_id = f"HTIL-{step:04d}"
            faults = scheduler.faults_for_step(step)
            fault_label = faults[0].type if faults else None

            if self.dry_run:
                traces.append(StepTrace(step, event_id, fault_label, "ok", False, "dry-run"))
                continue 

            cmd = ["ssh", "-o", "BatchMode=yes", self.host, "uptime"]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout_s, check=False)
            status = "ok" if proc.returncode == 0 else "aborted"
            traces.append(StepTrace(step, event_id, fault_label, status, False, f"rc={proc.returncode}"))

        return traces, 0, 0, 0
