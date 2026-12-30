from __future__ import annotations

import random 
from orchestrator.models import FaultEvent

class FaultScheduler:
    """Deterministic fault schedule mapped by step number."""

    def __init__(self, seed: int, faults: list[FaultEvent]) -> None:
        self.seed = seed
        self._rng = random.Random(seed)
        self._by_step: dict[int, list[FaultEvent]] ={}
        for fault in faults:
            self._by_step.setdefault(fault.at_step, []).append(fault)

    def faults_for_step(self, step: int) -> list[FaultEvent]:
        return list(self._by_step.get(step, []))

    def jitter_ms(self, base_ms: int = 10) -> int:
        return max(0, base_ms + self._rng.randint(-3, 7))
