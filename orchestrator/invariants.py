from __future__ import annotations

from orchestrator.models import InvariantPolicy, InvariantViolation, StepTrace


def evaluate_invariants(
    policy: InvariantPolicy,
    traces: list[StepTrace],
    silent_drops: int,
    duplicate_commits: int,
) -> list[InvariantViolation]:
    violations: list[InvariantViolation] = []

    final_lock = traces[-1].lock_held if traces else False 
    if not policy.allow_lock_leak and final_lock:
        violations.append(
            InvariantViolation(
                code="LOCK_LEAK",
                message="Lock remained held at the end of the scenario.",
            )
        )
    if silent_drops > policy.max_silent_drops:
        violations.append(
            InvariantViolation(
                code="SILENT_DROP_EXCEEDED",
                message=f"Silent drops {silent_drops} exceeded max {policy.max_silent_drops}.",
            )
        )

    if policy.require_idempotent and duplicate_commits > 0:
        violations.append(
            InvariantViolation(
                code="DUPLICATE_COMMIT",
                message=f"Detected {duplicate_commits} duplicate commits."
            )
        )

    return violations

