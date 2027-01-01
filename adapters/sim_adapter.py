from __future__ import annotations

from orchestrator.fault_scheduler import FaultScheduler
from orchestrator.models import Scenario, StepTrace


class SimAdapter:
    """Deterministic local simulator for coordinator + flush + dedup invariants."""

    def execute(
        self, scenario: Scenario, scheduler: FaultScheduler
    ) -> tuple[list[StepTrace], int, int, int]:
        traces: list[StepTrace] = []
        committed_events: set[str] = set()
        lock_held = False
        silent_drops = 0 
        duplicate_commits = 0

        for step in range(1, scenario.steps + 1):
            event_id = f"EVT-{step:04d}"
            faults = scheduler.faults_for_step(step)
            fault_types = [f.type for f in faults]
            lock_held = True 

            if "sigterm_mid_flush" in fault_types:
                # Abort flush and releade lock sefely during recovery.
                lock_held = False
                traces.append(StepTrace(step, event_id, "sigterm_mid_flush", "aborted", lock_held, "recovered"))
                continue

            if "corrupt_payload" in fault_types:
                lock_held = False
                traces.append(StepTrace(step, event_id, "corrupt_payload", "corrupt", lock_held, "rejected"))
                continue 

            if "duplicate_event" in fault_types:
                event_id = f"EVT-{max(1, step - 1):04d}"
                if event_id in committed_events:
                    # Idempotent replay: already committed, so skip without a second commit.
                    lock_held = False
                    traces.append(StepTrace(step, event_id, "duplicate_event", "ok", lock_held, "deduplicated"))
                    continue

            elif event_id in committed_events:
                duplicate_commits += 1
                lock_held = False
                traces.append(StepTrace(step, event_id, "timeout", "retried", lock_held, "retry-ok"))
                continue

            if "timeout" in fault_types:
                _ = scheduler.jitter_ms(25)
                lock_held = False
                traces.append(StepTrace(step, event_id, "timeout", "retried", lock_held, "retry-ok"))
                continue

            committed_events.add(event_id)
            lock_held = False
            traces.append(StepTrace(step, event_id, None, "ok", lock_held, "committed"))

        final_locks = 1 if lock_held else 0
        return traces, silent_drops, duplicate_commits, final_locks
