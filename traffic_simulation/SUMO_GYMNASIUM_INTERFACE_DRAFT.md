# EcoTwin – SUMO–Gymnasium Integration Interface (Draft)

- **Date:** December 27, 2026
- **Module:** Member 1 – Traffic Simulation & Environment (SUMO)
- **Branch:** `member-1-sumo`
- **Target Junction:** `A1` only (initial RL integration scope)
- **Status:** Draft specification — **no code, XML, route, config, backend, or frontend files implemented or modified**
- **Reference:** [INTEGRATION_READINESS_REPORT.md](INTEGRATION_READINESS_REPORT.md)

> **Labeling Convention**
> - **Verified:** Confirmed from existing repository code, XML, or Git state.
> - **Proposed:** Draft interface design recommended by Member 1 (not yet implemented).
> - **Pending Confirmation:** Requires agreement from Member 2 and/or backend/frontend owners before implementation.

---

## 1. Purpose

This document defines a **draft integration interface** between Member 1's SUMO traffic simulation module and Member 2's Gymnasium / PPO Reinforcement Learning module for junction `A1`. It also outlines a proposed data contract so future **FastAPI backend** and **React frontend** modules can consume live simulation metrics cleanly without tightly coupling to SUMO internals.

- **Verified:** Day 1 inspection completed; working tree on `member-1-sumo` was clean prior to creating this draft.
- **Proposed:** Establish clear boundaries before writing any integration wrapper code.
- **Pending Confirmation:** All shared interface schemas, action timings, and reward-related metrics remain provisional until confirmed by the team.

---

## 2. Existing SUMO Capabilities

Summarized from the Day 1 readiness inspection (see `INTEGRATION_READINESS_REPORT.md` for full XML/code evidence):

| Capability | Status | Key Detail |
|---|---|---|
| **A1 network & signal configs** | **Verified** | `eco_twin_signals_v2.net.xml` (`A1`, `type="actuated"`, `programID="0"`, 4 phases, `0`–`300` s, default `1.0` s step length) in `signal_simulation.sumocfg` and `high_traffic_signals.sumocfg`. |
| **A1 incoming lanes** | **Verified** | Unique controlled lanes: `A2A1_0` (North), `B1A1_0` (East), `A0A1_0` (South). |
| **Basic A1 observations** | **Verified** | `SignalController.get_traffic_state("A1")` exposes `vehicle_count`, `waiting_vehicles`, `current_phase`, and `signal_state` using `set(getControlledLanes("A1"))`. |
| **TraCI session model** | **Verified** | `SignalController` does **not** call `traci.start()` or `traci.close()`; it reads from an active caller-owned TraCI connection. |
| **Adaptive baseline** | **Verified** | `AdaptiveSignalController` is a rule-based green-extension baseline across 4 junctions; **not** suitable as the RL controller. |
| **CO₂ monitoring** | **Verified (Missing)** | Not currently implemented anywhere in `traffic_simulation/`. |
| **A1-specific average speed & queue length** | **Verified (Partial / Missing)** | Average speed is network-wide only; explicit queue length (meters or per-lane) is missing. |
| **Signal safety concern (`linkIndex=6`)** | **Verified (Unresolved)** | `A0A1 → A1B1` right turn stays `G` in all 4 phases (including yellow phases `1` and `3`). |

---

## 3. Proposed Observation Interface

> **Pending Confirmation:** The final Gymnasium `observation_space` vector, normalization, and per-lane vs. junction-total granularity remain **provisional** until Member 2 confirms her RL design.

| Variable | Exists Now? | How SUMO Could Provide It | Additional Implementation Needed? | Member 2 Confirmation Needed? |
|---|---|---|---|---|
| **Vehicle count** | **Verified** (junction total) | `traci.lane.getLastStepVehicleNumber(lane)` over `set(getControlledLanes("A1"))` (already in `SignalController.get_traffic_state("A1")`) | Optional: per-lane breakdown (`A2A1_0`, `B1A1_0`, `A0A1_0`) | **Yes** — total vs. per-lane |
| **Average vehicle speed** | **Verified** (network-wide only) | `traci.lane.getLastStepMeanSpeed(lane)` or mean `traci.vehicle.getSpeed(veh_id)` on A1's incoming lanes | **Yes** — add A1-specific speed calculation (m/s or km/h) | **Yes** — include/exclude & units |
| **Waiting vehicles** | **Verified** (junction total) | `traci.lane.getLastStepHaltingNumber(lane)` over `set(getControlledLanes("A1"))` (already in `SignalController.get_traffic_state("A1")`) | Optional: per-lane breakdown; optional accumulated waiting time (`getWaitingTime()`) | **Yes** — halted count vs. wait time, total vs. per-lane |
| **Queue length** | **Missing** | Halted-vehicle count proxy per lane, or physical jam length in meters if required | **Yes** — define and implement metric | **Yes** — exact definition (vehicles vs. meters) |
| **Current signal phase** | **Verified** | `traci.trafficlight.getPhase("A1")` (phase index `0`–`3`, already in `SignalController.get_traffic_state("A1")`) | Optional: one-hot or logical green/yellow encoding | **Yes** — raw index vs. encoded |
| **Signal state** | **Verified** | `traci.trafficlight.getRedYellowGreenState("A1")` (9-char `G`/`g`/`y`/`r` string, already in `SignalController.get_traffic_state("A1")`) | Optional: keep for logging/debugging if RL prefers numeric phase | **Yes** — whether needed in RL observation or info dict only |
| **CO₂ emissions** | **Missing** | `traci.lane.getCO2Emission(lane)` (rate in **mg/s**) over deduplicated A1 lanes; step mass = `rate * traci.simulation.getDeltaT()` (**mg**) | **Yes** — add read-only CO₂ helper separating rate (`mg/s`) from accumulated mass (`mg`) | **Yes** — observation vs. reward/info only, and spatial boundary (incoming vs. internal vs. network) |

---

## 4. Proposed Action Interface

- **Proposed action space:** `Discrete(2)` (two green-phase actions only).
- **Proposed mapping for junction `A1`:**

| RL Action | Target A1 Green Phase | XML State String | Controlled Movement Summary |
|---:|---:|---|---|
| **`0`** | Phase **`0`** | `GggrrrGGg` | North–South (`A2A1`, `A0A1`) green; East (`B1A1`) red |
| **`1`** | Phase **`2`** | `rrrGGgGrr` | East (`B1A1`) green (+ always-green `linkIndex=6` right turn); N–S straight/left/U-turn red |

- **Core rule (Proposed):**
  - The RL agent **must only select green-phase actions (`0` or `1`)**.
  - The RL agent **must never directly select yellow phases `1` or `3`**.
  - Direct calls to `SignalController.change_phase("A1", phase)` bypass yellow transitions and should **not** be exposed directly to the RL agent.
- **Status:** Draft specification only — **not yet implemented**.
- **Pending Confirmation:** Decision interval (every `1` s vs. every `5` s) and behavior when an action requests a switch during yellow or before minimum green expires (ignore vs. queue).

---

## 5. Safe Signal Transition Requirements

### Verified A1 Phase Cycle
- `0` (`GggrrrGGg`, green, `minDur=5` s, `maxDur=50` s) → `1` (`yyyrrrGyy`, yellow, `3` s) → `2` (`rrrGGgGrr`, green, `minDur=5` s, `maxDur=50` s) → `3` (`rrryyyGrr`, yellow, `3` s) → `0`.
- **No explicit all-red phase** exists in `eco_twin_signals_v2.net.xml`.

### Proposed Safe Transition Rules
1. **Green-to-green transitions must always pass through yellow:**
   - Green phase `0` → Yellow phase `1` (`3` s) → Green phase `2`.
   - Green phase `2` → Yellow phase `3` (`3` s) → Green phase `0`.
2. **Yellow duration:** Enforce full **`3` seconds** before entering the target green phase.
3. **Minimum green duration:** Enforce at least **`5` seconds** (`minDur="5"`) before allowing a green-phase switch.
4. **Yellow lock:** Do not accept a conflicting switch request while A1 is currently in phase `1` or `3`.
5. **Explicit phase-index checks:** Identify green vs. yellow strictly by phase index (`0`/`2` vs. `1`/`3`), **never** by checking `"Gg"` in the state string (because `linkIndex=6` is `G` in all 4 phases).

### Pending Safety Review (Blocker Before Implementation Approval)
- **Unresolved `linkIndex=6` concern:** `A0A1 → A1B1` (South-to-East right turn) remains `G` in all 4 phases (including yellow phases `1` and `3`). A movement-conflict review against `B1A1 → A1B1` (`linkIndex=5`) and downstream lane `A1B1_0` capacity must be completed before approving the final transition wrapper.
- **No changes made:** Existing `<tlLogic id="A1" type="actuated" programID="0">` in `eco_twin_signals_v2.net.xml` remains untouched.

---

## 6. TraCI Connection Design

- **Proposed single-instance model:**
  - Member 2's Gymnasium environment owns **one SUMO instance** (`traci.start(...)` on `reset()`, `traci.simulationStep()` on `step()`, `traci.close()` on `close()`).
  - Member 1's control and measurement helpers read/command junction `A1` through that **same active TraCI connection** and never start a second SUMO process.

| Existing Component | Reusable Inside Gymnasium? | Reason |
|---|---|---|
| `SignalController` (`signal_controller.py`) | **Yes (Verified — read methods)** | Does not call `traci.start()`/`traci.close()`; `get_traffic_state("A1")` safely queries the active session. Direct `change_phase()` should be wrapped before RL use. |
| Future A1 safe wrapper & CO₂ helper | **Yes (Proposed)** | Designed specifically to share the caller's active TraCI session. |
| `traffic_monitor.py` | **No (Verified)** | Standalone script that calls `traci.start()` and `traci.close()`. |
| `signal_monitor.py` | **No (Verified)** | Standalone script that calls `traci.start()` and `traci.close()` (and logs `len(lanes)` without deduplication). |
| `signal_performance_comparison.py` | **No (Verified)** | Standalone benchmark runner that opens/closes its own SUMO instances. |
| `AdaptiveSignalController` | **No — keep separate (Verified)** | Heuristic baseline that controls all 4 junctions and only extends green via `setPhaseDuration()`. |

- **Pending Confirmation:** Python import path / packaging layout between Member 1's `traffic_simulation/scripts/` and Member 2's Gymnasium package.

---

## 7. Proposed SUMO-to-Backend Data Format

> **Proposed example only — NOT a finalized FastAPI schema.** Backend field names, types, nesting, and units require confirmation with the backend owner.

### Proposed Data Fields (Per Simulation Update)
- Simulation time (`simulation_time_s`)
- Junction ID (`junction_id`)
- Vehicle count (`vehicle_count`)
- Average speed (`average_speed_kmh`)
- Waiting vehicles (`waiting_vehicles`)
- Congestion level (`congestion_level` — e.g., `NO TRAFFIC`, `LOW`, `MODERATE`, `HIGH` reusing `congestion_detector.py` concepts)
- Current signal phase (`current_phase`) and optional signal state (`signal_state`)
- CO₂ emission rate (`co2_rate_mg_s`) and accumulated episode CO₂ mass (`co2_accumulated_mg`)

### Illustrative JSON Example (Proposed — Not Final)

```json
{
  "simulation_time_s": 120.0,
  "junction_id": "A1",
  "vehicle_count": 14,
  "average_speed_kmh": 18.4,
  "waiting_vehicles": 6,
  "congestion_level": "MODERATE",
  "current_phase": 0,
  "signal_state": "GggrrrGGg",
  "co2_rate_mg_s": 42850.5,
  "co2_accumulated_mg": 3894120.0
}
```

- **Proposed transport:** The backend (FastAPI) can read or receive these snapshots and broadcast live updates via REST endpoints and/or WebSockets.
- **Scope note:** No FastAPI routes or WebSocket handlers are implemented in this task.

---

## 8. Frontend Compatibility Considerations

- **Proposed consumer:** A React dashboard can subscribe to the backend's FastAPI/WebSocket stream to display:
  - Live junction `A1` traffic metrics (vehicle count, average speed, waiting vehicles).
  - Current signal phase & human-readable phase label (e.g., North–South Green, East Green, Yellow transition).
  - Congestion level badge/indicator.
  - Instantaneous CO₂ emission rate (`mg/s`) and cumulative emitted mass (`mg` / `g` / `kg`).
  - Baseline vs. Adaptive vs. RL comparison summaries (future phase).
- **Design guideline (Proposed):** Keep raw SUMO-internal concepts (e.g., raw `traci` objects, bare link-index arrays) behind the SUMO/backend boundary so the React frontend receives clean, JSON-serializable values with explicit unit suffixes.
- **Scope note:** No frontend components are implemented in this task.

---

## 9. Module Responsibilities

| Module / Owner | Proposed Responsibilities | Status |
|---|---|---|
| **Member 1 (SUMO / Simulation)** | Network (`eco_twin_signals_v2.net.xml`), routes, `.sumocfg` scenarios, A1 safe signal-transition interface, A1 traffic observations, CO₂ measurement helper, and non-RL baseline scripts. | **Verified / Proposed** |
| **Member 2 (Gymnasium / RL)** | Single-instance SUMO lifecycle inside Gymnasium `Env`, final `observation_space` / `action_space`, reward function, and PPO training/evaluation. | **Proposed / Pending Confirmation** |
| **Backend Owner** | FastAPI endpoints, WebSocket streaming, snapshot validation/schemas, and delivery of simulation metrics to clients. | **Proposed / Pending Confirmation** |
| **Frontend Owner** | React dashboard, real-time visualizations for traffic, signal status, congestion, and CO₂ emissions. | **Proposed / Pending Confirmation** |

> All **cross-module interfaces** (observation vector, action timing, CO₂ boundaries, JSON snapshot schema, and WebSocket event format) require **joint team confirmation** before implementation.

---

## 10. Open Questions & Pending Confirmations

1. **Member 2 – Observation space:** Exact feature list, junction total vs. per-lane (`A2A1_0`, `B1A1_0`, `A0A1_0`), normalization, and whether `signal_state` belongs in observations or info only.
2. **Member 2 – Queue length:** Confirm whether halted vehicle count (`getLastStepHaltingNumber`) is sufficient or physical queue length in meters is needed.
3. **Member 2 – Action & decision timing:** Confirm decision interval (`1` s vs. `5` s) and handling of requests received during yellow or `minDur`.
4. **Member 2 – CO₂ boundary:** Confirm incoming lanes only (`A2A1_0`, `B1A1_0`, `A0A1_0`), incoming + internal (`:A1_*`), or full network.
5. **Member 2 – Training scenario & episode length:** Confirm `medium_traffic.rou.xml`, `high_traffic.rou.xml`, or both, and whether `300` s is the episode length.
6. **Team – `linkIndex=6` safety review:** Confirm whether `A0A1 → A1B1` staying `G` in all 4 phases is safe and intentional.
7. **Team – Signal program type:** Confirm whether `A1` stays `type="actuated"` or switches to `static` when RL-controlled (do **not** change until approved).
8. **Team – Other junctions (`B0`, `B1`, `C1`):** Confirm they remain on SUMO's default `actuated` program during A1-only RL training.
9. **Backend & Frontend owners:** Confirm final JSON field names, units (e.g., `mg` vs. `g` vs. `kg`), update frequency, and WebSocket message contract.
10. **Team – Packaging/imports:** Confirm how Member 2's Gymnasium code imports Member 1's SUMO helpers.

---

## 11. Next Implementation Prerequisites

Implementation of the A1 safe RL wrapper, extended observation helper, and CO₂ helper should **only begin after**:

1. **Member 2 confirms** the observation space, queue-length definition, action/decision interval, CO₂ boundary, and target `.sumocfg`/episode length.
2. **The `linkIndex=6` movement-conflict review** is completed and recorded.
3. **Safe transition design is approved** (yellow-phase lock, `3` s yellow duration, `5` s min green, and `actuated` vs. `static` decision).
4. **Explicit user approval** is given before modifying any XML signal program or adding new Python code.
