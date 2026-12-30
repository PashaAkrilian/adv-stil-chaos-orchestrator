from __future__ import annotations 

from dataclasses import dataclass, field
from typing import Any

@dataclass(frozen=True)
class FaultEvent:
    at_step: int 
    type: str
    target:str


@dataclass(frozen=True)
class InvariantPolicy:
    max_silent_drops: int = 0
    allow_lock_leak: bool = False
    require_idempotent: bool = True 
    

@dataclass(frozen=True)
class Scenario:
    name: str
    seed: int 
    steps: int
    faults: list[FaultEvent]
    invariants: InvariantPolicy


@dataclass
class StepTrace:
    step_id: int 
    event_id: str 
    fault_injected: str | None
    status: str # ok | retried | aborted | dropped | corrupt 
    lock_held: bool
    detail: str = ""


@dataclass
class RunReport:
    scenario_name: str
    seed: str
    adapter: str
    passed: bool 
    total_steps: int 
    silent_drops: int 
    duplicate_commits: int
    final_locks_held: int
    traces: list[StepTrace] = field(default_factory=list)
    violations: list[InvariantViolation] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class InvariantViolation:
    code: str
    message: str
