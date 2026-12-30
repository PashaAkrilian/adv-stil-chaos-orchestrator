from __future__ import annotations

import argparse
import json
from pathlib import Path

from adapters.jetson_ssh_hook import JetsonSshHook
from adapters.sim_adapter import SimAdapter
from orchestrator.fault_scheduler import FaultScheduler
from orchestrator.invariants import evaluate_invariants
from orchestrator.junit_exporter import write_reports
from orchestrator.models import FaultEvent, InvariantPolicy, RunReport, Scenario

def load_scenario(path: Path, seed_override: int | None = None) -> Scenario:
    raw = json.loads(path.read_text(encoding="utf-8"))
    faults = [
        FaultEvent(
            at_step=int(f["at_step"]),
            type=str(f["type"]),
            target=str(f["target"]),
        )
        for f in raw.get("faults", [])
    ]
    inv_raw = raw.get("invariants", {})
    policy = InvariantPolicy(
        max_silent_drops=int(inv_raw.get("max_silent_drops", 0)),
        allow_lock_leak=bool(inv_raw.get("allow_lock_leak", False)),
        require_idempotent=bool(inv_raw.get("required_idempotent", True)),
    )
    seed = int(seed_override if seed_override is not None else raw["seed"])
    return Scenario(
        name=str(raw["name"]),
        seed=seed,
        steps=int(raw["steps"]),
        faults=faults,
        invariants=policy,
    )


def run_scenario(scenario: Scenario, adapter_name: str, dry_run: bool = True) -> RunReport:
    scheduler = FaultScheduler(scenario.seed, scenario.faults)
    if adapter_name == "sim":
        adapter = SimAdapter()
    elif adapter_name == "htil-hook":
        adapter = JetsonSshHook(dry_run=dry_run)
    else:
        raise ValueError(f"Unsupported adapter: {adapter_name}")

    traces, silent_drops, duplicate_commits, final_locks = adapter.execute(scenario, scheduler)
    violations = evaluate_invariants(scenario.invariants, traces, silent_drops, duplicate_commits)
    return RunReport(
        scenario_name=scenario.name,
        seed=scenario.seed,
        adapter=adapter_name,
        passed=len(violations) == 0,
        total_steps=len(traces),
        silent_drops=silent_drops,
        duplicate_commits=duplicate_commits,
        final_locks_held=final_locks,
        traces=traces,
        violations=violations,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="STIL Chaos Orchestartor CLI")
    parser.add_argument("--scenario", required=True, type=Path)
    parser.add_argument("--seed-override", type=int, default=None)
    parser.add_argument("--adapter", choices=["sim", "htil-hook"], default="sim")
    parser.add_argument("--execute-ssh", action="store_true", help="Enable live SSH hook (dafault: dry-run)")
    parser.add_argument("--output-dir", type=Path, default=Path("artifact"))
    args = parser.parse_args()

    scenario = load_scenario(args.scenario, args.seed_override)
    report = run_scenario(scenario, args.adapter, dry_run=not args.execute_ssh)
    json_path, xml_path = write_reports(report, args.output_dir)
    print(f"scenario={report.scenario_name} passed={report.passed} json={json_path} xml={xml_path}")
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
