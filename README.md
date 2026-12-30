# ADV STIL Chaos Orchestrator

**Deterministic Software-in-the-Loop (STIL) Chaos Engineering, Formal Invariant Verification & Safe Hardware-in-the-Loop (HTIL) Edge Testing Bridge**

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Zero Runtime Dependencies](https://img.shields.io/badge/Dependencies-0%20(Stdlib%20Only)-2EA44F)
![Schema Draft 2020-12](https://img.shields.io/badge/Contract-JSON%20Schema%202020--12-0A66C2)
![CI Output](https://img.shields.io/badge/Telemetry-JSON%20%2B%20JUnit%20XML-F59E0B)
![Target](https://img.shields.io/badge/Target-STIL%20Sim%20%7C%20Jetson%20Nano%20HTIL-76B900)
![Release](https://img.shields.io/badge/Release-v0.1.0--stil-6366F1)

---

## Why This Project Exists

Distributed event ingestion and edge-to-cloud pipelines—spanning **coordinators, batch flush workers, replay workers, and edge gateways**—rarely fail on happy-path unit tests. Real production incidents happen under compound operational faults:

- A **`SIGTERM` mid-batch flush** leaves a distributed lock held indefinitely (**lock leak**).
- Upstream **network timeouts and retry storms** drop unacknowledged events (**silent data loss**).
- At-least-once **duplicate event replays** corrupt downstream state when idempotency breaks (**duplicate commits**).
- **Corrupted ingress payloads** poison worker state or stall pipelines.

Traditional chaos testing is often noisy and non-reproducible, making failures painful to debug or gate in CI/CD.

**ADV STIL Chaos Orchestrator** solves this by turning fault injection into a **100% deterministic, seed-reproducible verification workflow**. Declarative JSON scenarios drive pluggable execution adapters—from a fast local **STIL simulator** to a safe-by-default **HTIL SSH bridge targeting NVIDIA Jetson Nano**—and automatically evaluate execution traces against formal safety invariants with native CI/CD (`junit.xml` + `report.json`) outputs.

---

## Key Engineering Highlights

| Competency | Implementation Detail |
| :--- | :--- |
| **Deterministic Fault Scheduling** | `FaultScheduler` maps faults by exact execution step and isolates latency jitter via `random.Random(seed)`, ensuring identical failure schedules across local machines and CI pipelines. |
| **Formal Invariant Verification** | `evaluate_invariants()` programmatically audits execution traces against strict policy rules (`LOCK_LEAK`, `SILENT_DROP_EXCEEDED`, `DUPLICATE_COMMIT`) instead of brittle log scraping. |
| **Contract-First Design** | Chaos scenarios follow a declarative **JSON Schema Draft 2020-12** contract (`contracts/scenario.schema.json`), decoupling fault definitions from orchestration code. |
| **STIL-to-HTIL Adapter Pattern** | Clean adapter boundary supports both rapid local state-machine verification (`SimAdapter`) and hardware-level edge probing (`JetsonSshHook` with `dry_run=True` safety guard, `BatchMode=yes`, and strict subprocess timeouts). |
| **Trace Regression Diffing** | `diff_traces()` compares expected vs. actual `StepTrace` sequences (`step_id`, `status`, `lock_held`) to isolate behavioral drift down to the exact step. |
| **Zero-Dependency CI Telemetry** | Written purely with the **Python Standard Library** (`dataclasses`, `json`, `xml.etree.ElementTree`, `argparse`, `subprocess`, `unittest`), producing both machine-readable `report.json` and CI-native `junit.xml`. |

---

## System Architecture

```mermaid
flowchart LR
    A["Scenario JSON (scenarios/*.json)"] --> C["CLI & Loader (orchestrator/runner.py)"]
    B["Schema Contract (contracts/scenario.schema.json)"] -. "Defines contract" .-> A
    CLI["CLI Flags (--seed-override, --adapter, --execute-ssh)"] --> C

    C --> D["FaultScheduler (Seeded PRNG + Step Fault Map)"]
    D --> E{"Execution Adapter"}

    E -- "--adapter sim" --> F["SimAdapter (Local STIL State Machine)"]
    E -- "--adapter htil-hook" --> G["JetsonSshHook (Jetson Nano HTIL Probe, Dry-Run Default)"]

    F --> H["StepTrace Telemetry Stream"]
    G --> H

    H --> I["Invariant Engine (evaluate_invariants)"]
    H -. "Baseline Comparison" .-> J["Trace Differ (diff_traces)"]

    I --> K["Report Exporter (write_reports)"]
    K --> L["artifact/report.json (Full Trace & Metrics)"]
    K --> M["artifact/junit.xml (CI/CD Test Report)"]
```

---

## Fault Taxonomy & Verified Safety Invariants

### Supported Fault Injection Types

Defined in `contracts/scenario.schema.json` and executed across coordinator, flush, gateway, and replay targets:

| Fault Type | Example Target | Failure Mode Modeled | Expected Resilient Behavior (STIL) |
| :--- | :--- | :--- | :--- |
| `sigterm_mid_flush` | `flush-worker` | Worker receives termination signal mid-batch flush | Aborts flush cleanly and releases active lock (`status="aborted"`, `lock_held=False`, `detail="recovered"`). |
| `corrupt_payload` | `gateway` | Malformed or corrupted ingress frame arrives | Rejects payload without state corruption or lock leak (`status="corrupt"`, `lock_held=False`, `detail="rejected"`). |
| `timeout` | `coordinator` | Upstream coordinator/RPC stall | Applies deterministic seeded jitter (`jitter_ms`) and retries safely (`status="retried"`, `lock_held=False`, `detail="retry-ok"`). |
| `duplicate_event` | `replay-worker` | At-least-once replay of a previously emitted event ID | Exercises idempotency and deduplication safeguards against duplicate state commits. |

### Enforced Safety Invariants

Evaluated post-execution by `orchestrator/invariants.py`:

| Violation Code | Policy Field | Trigger Condition | Production Failure Prevented |
| :--- | :--- | :--- | :--- |
| `LOCK_LEAK` | `allow_lock_leak: false` | Final step terminates with `lock_held == True` | Crashed/aborted workers leaving distributed coordinators permanently deadlocked. |
| `SILENT_DROP_EXCEEDED` | `max_silent_drops: 0` | `silent_drops > policy.max_silent_drops` | Silent telemetry/event loss under backpressure or fault recovery. |
| `DUPLICATE_COMMIT` | `require_idempotent: true` | `duplicate_commits > 0` | Double-writes or non-idempotent state mutations during replay storms. |

---

## Repository Structure

```text
adv-stil-chaos-orchestrator/
├── adapters/
│   ├── __init__.py
│   ├── sim_adapter.py               # Deterministic local STIL simulator (locks, flush, retries, dedup)
│   └── jetson_ssh_hook.py           # Safe HTIL edge hook targeting NVIDIA Jetson Nano (dry-run default)
├── contracts/
│   └── scenario.schema.json         # JSON Schema (Draft 2020-12) contract for chaos scenarios
├── orchestrator/
│   ├── __init__.py
│   ├── models.py                    # Typed dataclasses (Scenario, FaultEvent, StepTrace, RunReport, InvariantPolicy)
│   ├── fault_scheduler.py           # Deterministic step-indexed scheduler + seeded PRNG jitter
│   ├── invariants.py                # Formal safety invariant evaluator
│   ├── trace_diff.py                # Expected vs. actual StepTrace regression differ
│   ├── junit_exporter.py            # Dual artifact writer (report.json + junit.xml)
│   └── runner.py                    # CLI entrypoint and orchestration pipeline
├── scenarios/
│   ├── batch_sigterm_flush.json     # Mid-flush SIGTERM + corrupt payload resilience scenario
│   └── duplicate_storm_timeout.json # Coordinator timeout + duplicate event replay scenario
└── tests/
    ├── test_invariants.py           # Verifies LOCK_LEAK, SILENT_DROP_EXCEEDED, and DUPLICATE_COMMIT detection
    ├── test_scheduler.py            # Verifies seeded determinism across identical FaultScheduler instances
    └── test_trace_diff.py           # Verifies step status & lock regression detection
```

---

## Quick Start & Usage

### Prerequisites

- **Python 3.10+** (uses PEP 604 `X | Y` union types and `from __future__ import annotations`).
- **Zero external packages required** for runtime or `unittest` execution.

### 1. Run Unit Tests

Run via Python module mode so the repository root is included on `sys.path`:

```bash
python3 -m unittest discover -s tests -v
```

If `pytest` is installed in your environment:

```bash
python3 -m pytest -v
```

### 2. Run Built-in STIL Chaos Scenarios

```bash
# Scenario 1: Mid-flush SIGTERM recovery + corrupt payload rejection
python3 -m orchestrator.runner --scenario scenarios/batch_sigterm_flush.json

# Scenario 2: Coordinator timeout jitter + duplicate event replay
python3 -m orchestrator.runner --scenario scenarios/duplicate_storm_timeout.json
```

Override the PRNG seed or output directory dynamically for reproducible sweeps:

```bash
python3 -m orchestrator.runner \
  --scenario scenarios/batch_sigterm_flush.json \
  --seed-override 777 \
  --output-dir artifact/seed_777
```

### 3. Run HTIL Edge Hook (NVIDIA Jetson Nano)

By default, `htil-hook` runs in **safe dry-run mode** without initiating network connections:

```bash
# Safe dry-run (default)
python3 -m orchestrator.runner \
  --scenario scenarios/batch_sigterm_flush.json \
  --adapter htil-hook

# Live SSH probe (requires passwordless SSH key access to target host; BatchMode=yes, 5s timeout)
python3 -m orchestrator.runner \
  --scenario scenarios/batch_sigterm_flush.json \
  --adapter htil-hook \
  --execute-ssh
```

### CLI Options Reference

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--scenario` | *(required)* | Path to a scenario JSON file conforming to `contracts/scenario.schema.json`. |
| `--seed-override` | `None` | Overrides the `seed` defined inside the scenario JSON for deterministic replay/sweeps. |
| `--adapter` | `sim` | Execution backend: `sim` (local STIL simulator) or `htil-hook` (Jetson Nano SSH hook). |
| `--execute-ssh` | `False` | Opt-in flag enabling live SSH execution in `htil-hook` (otherwise runs in dry-run mode). |
| `--output-dir` | `artifact` | Directory where `report.json` and `junit.xml` artifacts are written. |

### Sample Execution Output

Running `scenarios/batch_sigterm_flush.json` produces:

```text
scenario=batch_sigterm_flush passed=True json=artifact/report.json xml=artifact/junit.xml
```

**Generated `artifact/report.json`:**

```json
{
  "scenario_name": "batch_sigterm_flush",
  "seed": 101,
  "adapter": "sim",
  "passed": true,
  "total_steps": 6,
  "silent_drops": 0,
  "duplicate_commits": 0,
  "final_locks_held": 0,
  "traces": [
    { "step_id": 1, "event_id": "EVT-0001", "fault_injected": null, "status": "ok", "lock_held": false, "detail": "committed" },
    { "step_id": 2, "event_id": "EVT-0002", "fault_injected": null, "status": "ok", "lock_held": false, "detail": "committed" },
    { "step_id": 3, "event_id": "EVT-0003", "fault_injected": "sigterm_mid_flush", "status": "aborted", "lock_held": false, "detail": "recovered" },
    { "step_id": 4, "event_id": "EVT-0004", "fault_injected": null, "status": "ok", "lock_held": false, "detail": "committed" },
    { "step_id": 5, "event_id": "EVT-0005", "fault_injected": "corrupt_payload", "status": "corrupt", "lock_held": false, "detail": "rejected" },
    { "step_id": 6, "event_id": "EVT-0006", "fault_injected": null, "status": "ok", "lock_held": false, "detail": "committed" }
  ],
  "violations": [],
  "extra": {}
}
```

**Generated `artifact/junit.xml`:**

```xml
<?xml version='1.0' encoding='utf-8'?>
<testsuite name="batch_sigterm_flush" tests="1" failures="0">
  <testcase classname="stil.sim" name="batch_sigterm_flush_seed_101" />
</testsuite>
```

---

## Defining Custom Chaos Scenarios

Create a new JSON file under `scenarios/` following `contracts/scenario.schema.json`:

```json
{
  "name": "edge_recovery_smoke",
  "seed": 404,
  "steps": 8,
  "faults": [
    { "at_step": 2, "type": "timeout", "target": "coordinator" },
    { "at_step": 5, "type": "sigterm_mid_flush", "target": "flush-worker" },
    { "at_step": 7, "type": "corrupt_payload", "target": "gateway" }
  ],
  "invariants": {
    "max_silent_drops": 0,
    "allow_lock_leak": false,
    "require_idempotent": true
  }
}
```

---

## Roadmap

- **Pre-Flight Schema Validation**: Enforce `contracts/scenario.schema.json` validation directly inside `runner.py` prior to execution.
- **Multi-Seed Fuzzing Matrix**: CLI batch runner that sweeps across seed ranges and executes `diff_traces()` against golden baseline traces.
- **Expanded HTIL Fault Actuators**: Extend `JetsonSshHook` beyond liveness probes to trigger controlled edge fault primitives (e.g., `tc netem` latency/packet loss and managed `systemd` signal injection on Jetson targets).
- **CI/CD Pipeline Integration**: Automated GitHub Actions matrix executing STIL scenarios and publishing `junit.xml` annotations on every pull request.

---

## Author

**Dimas Pasha Akrilian**  
GitHub: [@PashaAkrilian](https://github.com/PashaAkrilian)
