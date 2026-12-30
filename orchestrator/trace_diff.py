from __future__ import annotations

from orchestrator.models import StepTrace

def diff_traces(expected: list[StepTrace], actual: list[StepTrace]) -> list[str]:
    diffs: list[str] = []
    limit = max(len(expected), len(actual))
    for i in range(limit):
        if i >= len(expected):
            diffs.append(f"step[{i}]: extra actual step {actual[i].status}")
            continue 
        if i >= len(actual):
            diffs.append(f"step[{i}]: missing actual step (expected {expected[i].status})")
            continue
        e, a = expected[i], actual[i]
        if (e.step_id, e.status, e.lock_held) != (a.step_id, a.status, a.lock_held):
            diffs.append(
                f"step[{i}] id={e.step_id}: expected=({e.status}, lock={e.lock_held}) "
                f"actual=({a.status}, lock={a.lock_held})"
            )
    return diffs
