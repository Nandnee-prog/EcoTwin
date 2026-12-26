# EcoTwin – SUMO Integration Readiness Report (Junction A1)

- **Date:** December 26, 2026
- **Role:** Member 1 – Traffic Simulation & Environment (SUMO)
- **Repository:** `D:\EcoTwin`
- **Branch:** `member-1-sumo`
- **Scope:** Junction `A1` only (single SUMO instance controlled by Member 2's Gymnasium environment)
- **Status:** Day 1 inspection & planning complete — **no existing code, XML, route, or config files modified**

> **Labeling Convention**
> - **Verified:** Observed directly in repository files, XML definitions, or Git output on December 26, 2026.
> - **Proposed:** Recommended future design or implementation (not yet implemented).
> - **Open / Assumptions:** Unresolved questions requiring team confirmation before implementation.

---

## 1. Project Context & Member 1 Responsibilities

### Verified
- EcoTwin uses SUMO, TraCI, Gymnasium, and Reinforcement Learning to optimize urban traffic signals and reduce congestion, waiting time, and simulated vehicle CO₂ emissions.
- Existing SUMO assets, controllers, configs, routes, and baseline outputs reside inside `D:\EcoTwin\traffic_simulation\`.

### Proposed
- Start with **junction `A1` only**.
- Expose two logical RL actions (`Discrete(2)`) mapping only to the two green phases; never allow the RL agent to select a yellow phase directly.
- Handle yellow transitions automatically and safely in SUMO-side wrapper logic.
- Maintain strict ownership separation:
  - **Member 1:** SUMO network, routes, signal configuration, simulation-side control helpers, A1 observations, and CO₂ measurement.
  - **Member 2:** Gymnasium environment, observations, actions, rewards, and PPO training.
- Use **one SUMO instance**, owned and stepped by the Gymnasium environment.

### Open / Assumptions
- Confirm whether the other signalized junctions (`B0`, `B1`, `C1`) remain on SUMO's default `actuated` program during A1-only RL training.

---

## 2. Git Branch & Repository Status

### Verified
- **Repository root:** `D:\EcoTwin` (`D:/EcoTwin`)
- **Current branch:** `member-1-sumo` (tracking `origin/member-1-sumo`)
- **Working-tree status (prior to creating this report):** Clean — no uncommitted, staged, or untracked changes.
- No branch switches, Git config edits, commits, or pushes were performed.

### Proposed
- Keep all Member 1 SUMO inspection, documentation, and future approved changes on `member-1-sumo`.

### Open / Assumptions
- Confirm branch-review / merge workflow with Member 2 once integration code is ready.

---

## 3. Existing SUMO Architecture & File Structure

### Verified
Contents of `D:\EcoTwin\traffic_simulation\`:

| Folder / File | Contents |
|---|---|
| `README.md` | Project simulation documentation (8,453 bytes) |
| `network/` | `eco_twin.net.xml`, `eco_twin_backup.net.xml`, `eco_twin_signals.net.xml`, **`eco_twin_signals_v2.net.xml`** (46,803 bytes) |
| `routes/` | `eco_twin.rou.xml`, `low_traffic.rou.xml`, **`medium_traffic.rou.xml`** (16,374 bytes), **`high_traffic.rou.xml`** (31,635 bytes) |
| `config/` | `eco_twin.sumocfg`, `low_traffic.sumocfg`, `medium_traffic.sumocfg`, `high_traffic.sumocfg`, **`signal_simulation.sumocfg`**, **`high_traffic_signals.sumocfg`** |
| `scripts/` | `signal_controller.py`, `adaptive_signal_controller.py`, `signal_monitor.py`, `signal_analysis.py`, `signal_performance_comparison.py`, `traffic_monitor.py`, `congestion_detector.py`, `scenario_comparison.py`, `traffic_visualization.py`, `test_signal_controller.py`, `test_adaptive_controller.py` |
| `output/` | 6 CSV files (`scenario_comparison.csv`, `signal_analysis.csv`, `signal_data.csv`, `signal_performance_comparison.csv`, `traffic_analysis.csv`, `traffic_data.csv`) and 5 PNG plots in `output/graphs/` |

Signal simulation configuration settings verified from both signal `.sumocfg` files:
- `signal_simulation.sumocfg`: network `../network/eco_twin_signals_v2.net.xml`, routes `../routes/medium_traffic.rou.xml`, `begin="0"`, `end="300"`, default SUMO step length `1.0` s (no `<step-length>` tag).
- `high_traffic_signals.sumocfg`: network `../network/eco_twin_signals_v2.net.xml`, routes `../routes/high_traffic.rou.xml`, `begin="0"`, `end="300"`, default SUMO step length `1.0` s (no `<step-length>` tag).

### Proposed
- Standardize on `eco_twin_signals_v2.net.xml` with one agreed `.sumocfg` / route scenario for initial A1 integration and reproducible comparisons across Baseline, Adaptive, and RL runs.

### Open / Assumptions
- Confirm which traffic demand file (`medium_traffic.rou.xml`, `high_traffic.rou.xml`, or both) will be used for initial training vs. evaluation.
- Confirm whether `300` s episode length is sufficient for PPO training or should be adjusted later.

---

## 4. A1 Traffic-Light Configuration & Exact Phase Mapping

### Verified
Source: `traffic_simulation/network/eco_twin_signals_v2.net.xml` (lines 360–365):

```xml
<tlLogic id="A1" type="actuated" programID="0" offset="0">
    <phase duration="42" state="GggrrrGGg" minDur="5" maxDur="50"/>
    <phase duration="3"  state="yyyrrrGyy"/>
    <phase duration="42" state="rrrGGgGrr" minDur="5" maxDur="50"/>
    <phase duration="3"  state="rrryyyGrr"/>
</tlLogic>
```

- **Junction ID:** `A1` (3-way traffic-light junction)
- **Incoming lanes (`incLanes`):** `A2A1_0` (North), `B1A1_0` (East), `A0A1_0` (South)
- **Program type:** `actuated`
- **Program ID:** `0`
- **Offset:** `0`
- **Phase count:** `4` (indices `0`–`3`)
- **All-red phase:** **None** exists. Phases alternate directly between green and 3-second yellow transitions (`0 → 1 → 2 → 3 → 0`).

**Verified link index mapping** (`<connection ... tl="A1">`, lines 488–490, 500–502, 512–514):

| `linkIndex` | From → To | Direction | Meaning |
|---:|---|---|---|
| `0` | `A2A1` → `A1A0` | `s` | North → South (straight) |
| `1` | `A2A1` → `A1B1` | `l` | North → East (left turn) |
| `2` | `A2A1` → `A1A2` | `t` | North → North (U-turn) |
| `3` | `B1A1` → `A1A2` | `r` | East → North (right turn) |
| `4` | `B1A1` → `A1A0` | `l` | East → South (left turn) |
| `5` | `B1A1` → `A1B1` | `t` | East → East (U-turn) |
| `6` | `A0A1` → `A1B1` | `r` | South → East (right turn) — **`G` in all 4 phases** |
| `7` | `A0A1` → `A1A2` | `s` | South → North (straight) |
| `8` | `A0A1` → `A1A0` | `t` | South → South (U-turn) |

**Verified phase table:**

| Phase Index | Exact State String | `duration` (s) | `minDur` (s) | `maxDur` (s) | Phase Type |
|---:|---|---:|---:|---:|---|
| `0` | `GggrrrGGg` | `42` | `5` | `50` | **Green** — North–South (`A2A1`, `A0A1`) active; East (`B1A1`) red |
| `1` | `yyyrrrGyy` | `3` | *(not set)* | *(not set)* | **Yellow transition** — N–S going yellow (except `linkIndex="6"` stays `G`); East red |
| `2` | `rrrGGgGrr` | `42` | `5` | `50` | **Green** — East (`B1A1`) active (+ continuous right turn `A0A1→A1B1`); N–S straight/left/U-turn red |
| `3` | `rrryyyGrr` | `3` | *(not set)* | *(not set)* | **Yellow transition** — East going yellow (except `linkIndex="6"` stays `G`); N–S straight/left/U-turn red |

**Natural vs. TraCI transition behavior:**
- Under SUMO's own `actuated` program `0`, SUMO advances `0 → 1 → 2 → 3 → 0` and respects the 3 s yellow transitions (`1` and `3`).
- Calling `traci.trafficlight.setPhase("A1", phase)` directly jumps immediately to `phase` and **bypasses** yellow transitions unless guarded in Python.

### Proposed
Logical `Discrete(2)` RL action mapping:
- **Action `0`** → target green phase **`0`** (`GggrrrGGg`, North–South)
- **Action `1`** → target green phase **`2`** (`rrrGGgGrr`, East)
- Safe transition rule (to be approved before implementation):
  - If requested green phase matches current active green phase → hold/keep green.
  - If switching green phases → move to yellow (`0 → 1` or `2 → 3`), wait the full **`3` s** yellow duration, then enter the target green phase (`1 → 2` or `3 → 0`).
  - Ignore switch requests while already in yellow (`1` or `3`) and enforce a minimum green duration (matching `minDur="5"` s).

### Open / Assumptions
- **Unresolved traffic-safety concern (`linkIndex="6"` always green):** `linkIndex="6"` (`A0A1` → `A1B1`, South-to-East right turn) remains **`G` in all 4 phases** (including East green phase `2` and both yellow phases `1` and `3`). This must undergo a **movement-conflict review** (checking junction `<request foes="...">` / merge conflicts with `B1A1→A1B1` U-turn `linkIndex="5"` and downstream lane `A1B1_0` capacity) before finalizing the signal program for RL evaluation.
- Whether an explicit all-red clearance phase should be added later.
- Whether `A1` should remain `type="actuated"` or be switched to a `static` program when under RL control (do **not** change until approved).

---

## 5. `SignalController` Inspection Findings

### Verified
Source: `traffic_simulation/scripts/signal_controller.py` (71 lines):
- **Connection model:** Does **not** call `traci.start()`, `traci.connect()`, or `traci.close()`. It operates on the caller's active `traci` connection — compatible with the single-SUMO-instance design.
- **`get_phase_count(junction_id)`:** Reads active program logic via `getAllProgramLogics()` and `getProgram()` and returns `len(logic.phases)`.
- **`get_traffic_state(junction_id)`:**
  - Validates `junction_id in traci.trafficlight.getIDList()`.
  - Deduplicates lanes using `set(traci.trafficlight.getControlledLanes(junction_id))`.
  - Computes `vehicle_count` via `sum(traci.lane.getLastStepVehicleNumber(lane) ...)`.
  - Computes `waiting_vehicles` via `sum(traci.lane.getLastStepHaltingNumber(lane) ...)`.
  - Returns `junction_id`, `vehicle_count`, `waiting_vehicles`, `current_phase` (`traci.trafficlight.getPhase()`), and `signal_state` (`traci.trafficlight.getRedYellowGreenState()`).
- **`change_phase(junction_id, phase)`:**
  - Validates `junction_id`, integer type (rejecting `bool`), and range `0 <= phase < phase_count`.
  - Calls `traci.trafficlight.setPhase(junction_id, phase)` directly and prints a status message.
- **Safety gap:** Does **not** restrict callers to green phases (`0` or `2`). Calling `change_phase("A1", 2)` while in phase `0` (or `0` while in `2`) **bypasses the yellow transition phase**. Calling `change_phase("A1", 1)` or `3` directly selects a yellow phase.

### Proposed
- Preserve `change_phase()` as-is for backward compatibility with existing scripts.
- Add a separate A1-safe phase-transition helper/wrapper (only after design approval) that maps `Discrete(2)` actions to green phases `0`/`2` and enforces yellow transitions and minimum green duration.
- Make `print(...)` logging optional/configurable so RL training is not slowed down.

### Open / Assumptions
- Whether to add safe RL helper methods inside `SignalController` or create a new sibling module dedicated to A1 RL control.

---

## 6. `AdaptiveSignalController` Inspection Findings

### Verified
Source: `traffic_simulation/scripts/adaptive_signal_controller.py` (99 lines):
- Wraps `SignalController` using a bare sibling import `from signal_controller import SignalController` (requires `traffic_simulation/scripts/` on `sys.path`).
- Hardcoded parameters: `minimum_waiting_threshold = 3`, `minimum_green_time = 5`, `maximum_green_time = 50`, `extension_time = 5`, `decision_cooldown = 5`.
- **`select_junction()`:** Polls all 4 junctions (`A1`, `B0`, `B1`, `C1`) via `get_all_traffic_states()` and picks only the single junction with the highest `waiting_vehicles` (if `>= 3`).
- **`optimize_signals()`:**
  - **Never calls `setPhase()`** and never switches phases — it only extends the current phase using `traci.trafficlight.setPhaseDuration(junction_id, remaining_time + extension)`.
  - Checks `if not any(char in "Gg" for char in signal_state): return`.
  - Checks `getSpentDuration() >= 5` and `current_time - last_adjustment >= 5`.
- **Two verified defects:**
  1. **`G`-in-yellow check flaw (A1-specific):** Because `linkIndex="6"` is `G` during A1's yellow phases (`yyyrrrGyy`, `rrryyyGrr`), `any(char in "Gg" for char in signal_state)` evaluates to `True` even during yellow phases. Only the `phase_duration < 5` check accidentally prevents firing during a normal 3 s yellow phase.
  2. **`maximum_green_time` overshoot:** `extension` is capped by `50 - phase_duration` (spent time only), not `50 - (phase_duration + remaining_time)`. Extending a 42 s phase at `spent=10` s (`remaining=32` s) yields `47` s total; extending again at `spent=15` s (`remaining=32` s) pushes total phase duration to **`52` s**, exceeding `maxDur="50"`.
- **Conflict with SUMO's `actuated` program:** Both SUMO's internal actuated logic and `setPhaseDuration()` adjust phase end timing concurrently. Additionally, extending based on total junction waiting vehicles can extend a green phase even when queued vehicles are waiting on the red approach.

### Proposed
- **Do not use `AdaptiveSignalController` as the RL controller.** Keep it separate as a heuristic baseline for evaluating RL gains.
- Do not call `optimize_signals()` concurrently with the RL agent on `A1`.
- Reuse only the general concepts (`getSpentDuration()`, `minDur=5`, `maxDur=50`, cooldown interval) inside the future RL wrapper.

### Open / Assumptions
- Confirm whether the baseline defects (`G`-in-yellow check and `max_green` overshoot) should be fixed before producing final thesis/benchmark comparisons.

---

## 7. RL Observation Availability Table (Provisional)

> **Important:** The RL observation vector below is **provisional** and **not finalized** until Member 2 confirms the exact Gymnasium `observation_space`.

### Verified

| # | Observation Variable | Availability | Python File & Function | TraCI Method | Scope | Units & Interpretation | Limitations / Double-Counting Notes |
|---|---|---|---|---|---|---|---|
| 1 | **Vehicle count** | Already implemented | `signal_controller.py` — `SignalController.get_traffic_state("A1")` | `traci.lane.getLastStepVehicleNumber(lane)` | **A1-specific** (also network-wide in `traffic_monitor.py`) | Vehicles (integer count) | Deduplicated with `set(getControlledLanes("A1"))`. Junction total only (not per-lane). |
| 2 | **Average vehicle speed** | Partially available | `traffic_monitor.py` — `main()`; `signal_performance_comparison.py` — `run_simulation()` | `traci.vehicle.getSpeed(vehicle_id)` | **Network-wide only** | m/s (converted to km/h via `* 3.6`) | Not A1-specific and not in `SignalController`. |
| 3 | **Waiting vehicle count** | Already implemented | `signal_controller.py` — `SignalController.get_traffic_state("A1")` | `traci.lane.getLastStepHaltingNumber(lane)` | **A1-specific** (also network-wide in monitoring scripts) | Halted vehicles (speed < 0.1 m/s) | Deduplicated with `set(getControlledLanes("A1"))`. Junction total only; not accumulated waiting time (`getWaitingTime()`). |
| 4 | **Queue length** | Missing | *(None)* | *(Not used)* | — | Typically vehicles/lane or jam length in meters | Only halted-vehicle count exists as a proxy. |
| 5 | **Current signal phase** | Already implemented | `signal_controller.py` — `SignalController.get_traffic_state("A1")` | `traci.trafficlight.getPhase("A1")` | **A1-specific** | Phase index (`0`–`3`) | Raw phase index directly from SUMO. |
| 6 | **Current signal state** | Already implemented | `signal_controller.py` — `SignalController.get_traffic_state("A1")` | `traci.trafficlight.getRedYellowGreenState("A1")` | **A1-specific** | 9-character `G`/`g`/`y`/`r` string | `signal_monitor.py` also logs this to CSV (note: logs `len(lanes)` without `set(...)` deduplication). |

**Single-SUMO-instance compatibility:**
- **Reusable directly:** `SignalController.get_traffic_state("A1")` (does not call `traci.start()` or `traci.close()`).
- **Not directly reusable as library functions:** `traffic_monitor.py`, `signal_monitor.py`, and `signal_performance_comparison.py` each manage their own `traci.start()` / `traci.close()` lifecycle.

### Proposed
- Extend A1 observation retrieval (after Member 2 confirms the schema) to include:
  - A1-specific average vehicle speed (e.g., `traci.lane.getLastStepMeanSpeed(lane)` or mean speed of vehicles on A1's incoming lanes).
  - Optional per-lane breakdown (`A2A1_0`, `B1A1_0`, `A0A1_0`) so the agent can distinguish North–South vs. East demand.
  - Explicit queue-length metric if distinct from `getLastStepHaltingNumber()`.

### Open / Assumptions
- Final Gymnasium `observation_space` vector, normalization ranges, per-lane vs. junction-total granularity, and exact queue-length definition are pending Member 2's confirmation.

---

## 8. CO₂ Measurement Readiness, Units & Aggregation Approach

### Verified
- A recursive search of all files in `D:\EcoTwin\traffic_simulation\` for `CO2`, `co2`, `emission`, and `fuel` returned **0 matches**.
- CO₂ emission collection is **not currently implemented** anywhere in `traffic_simulation/`.
- Both signal configs (`signal_simulation.sumocfg`, `high_traffic_signals.sumocfg`) omit `<step-length>`, so SUMO defaults to `1.0` s per simulation step.

### Proposed
- **Candidate TraCI methods:**
  - Per-lane: `traci.lane.getCO2Emission(laneID)` → instantaneous rate in **mg/s**
  - Per-vehicle: `traci.vehicle.getCO2Emission(vehID)` → instantaneous rate in **mg/s**
- **Avoiding double-counting:** Deduplicate A1's incoming lanes first via `set(traci.trafficlight.getControlledLanes("A1"))` (`A2A1_0`, `B1A1_0`, `A0A1_0`).
- **Rate vs. emitted mass aggregation:**
  - Per simulation step: `step_mass_mg = rate_mg_per_s * traci.simulation.getDeltaT()`
  - Over an RL decision interval or episode: sum `step_mass_mg` across steps.
  - Conversions: `g = mg / 1000`, `kg = mg / 1_000_000`.
- **Exposure without extra SUMO instance:** Add a read-only helper using the active `traci` connection that returns both `co2_rate_mg_s` and `co2_step_mass_mg`.

### Open / Assumptions
- No custom `emissionClass` is configured in the inspected scripts; SUMO uses its default emission model (simulated estimates, not real-world measurements).
- Confirm whether Member 2 wants incoming-lane CO₂ only (`A2A1_0`, `B1A1_0`, `A0A1_0`), internal junction lanes (`:A1_*`) included, or full-network CO₂ for evaluation.
- Baseline, Adaptive, and RL comparisons must use identical routes, duration (`300` s), and vehicle emission definitions.

---

## 9. Identified Integration Risks & Limitations

| # | Risk / Limitation | Status | Potential Impact | Proposed Mitigation |
|---:|---|---|---|---|
| 1 | Direct `setPhase()` in `SignalController.change_phase()` | **Verified** | Jumps straight between green phases `0` and `2`, bypassing 3 s yellow phases `1` and `3`. | Introduce a safe A1 transition wrapper enforcing `0→1→2` and `2→3→0`. |
| 2 | Unchecked phase argument (`1` or `3`) | **Verified** | RL agent or caller could directly select a yellow phase. | Restrict RL action space to `Discrete(2)` mapped strictly to green phases `0` and `2`. |
| 3 | `linkIndex="6"` (`A0A1→A1B1`) always `G` | **Verified** | Potential traffic-safety/conflict issue; also breaks naive `"Gg"` green-phase checks. | Perform movement-conflict review; detect phase types by explicit phase index (`0`/`2` vs. `1`/`3`), not substring matching. |
| 4 | Conflict with SUMO `actuated` program | **Verified** | SUMO's internal actuation can compete with external TraCI control. | Decide with team whether to keep `actuated` or switch A1 to `static` when RL-controlled (pending approval). |
| 5 | `AdaptiveSignalController` `max_green` overshoot | **Verified** | Total green phase can exceed `50` s (e.g., `52` s). | Keep separate as baseline; optionally fix before final benchmark comparisons. |
| 6 | Confusing CO₂ rate (`mg/s`) with mass (`mg`) | **Proposed risk** | Incorrect rewards or inflated/misscaled CO₂ metrics if step length changes. | Multiply by `traci.simulation.getDeltaT()` and name fields explicitly (`co2_rate_mg_s`, `co2_step_mass_mg`). |
| 7 | Double-counting lanes without `set(...)` | **Verified in `signal_monitor.py`** | Overcounts vehicles/halting/CO₂ by summing per link index instead of per physical lane. | Always use `set(traci.trafficlight.getControlledLanes("A1"))`. |
| 8 | Bare sibling import in `adaptive_signal_controller.py` | **Verified** | `from signal_controller import SignalController` fails when imported from repo root. | Use clean package-relative or explicit imports in new integration code. |
| 9 | Per-call `print(...)` inside `change_phase()` | **Verified** | Excessive console output slows down RL training loops. | Add configurable verbosity or keep RL wrapper quiet by default. |

### Open / Assumptions
- Priority order and acceptable trade-offs (e.g., whether to add an all-red phase) remain to be agreed by the team.

---

## 10. Proposed SUMO–Gymnasium Integration Responsibilities

### Verified
- Existing scripts already keep `SignalController` free of `traci.start()`/`traci.close()`, enabling single-instance control.

### Proposed

| Area | Member 1 (SUMO / Simulation) | Member 2 (Gymnasium / RL) |
|---|---|---|
| Network, routes & signal XML | Owns `network/`, `routes/`, `config/` | Consumes agreed `.sumocfg` path |
| SUMO lifecycle (`start`, `step`, `reset`, `close`) | Documents required flags/config | Owns single SUMO instance in Gymnasium `Env` |
| Signal control | Provides safe A1 action wrapper (`0/1` → green `0/2` with 3 s yellow transitions) | Calls wrapper with `Discrete(2)` action |
| Observations | Provides read-only A1 observation helper (no extra SUMO instance) | Formats/normalizes into `observation_space` |
| CO₂ measurement | Provides A1 CO₂ rate (`mg/s`) & step mass (`mg`) helper | Integrates CO₂ into reward/metrics |
| Baselines | Maintains Fixed/Actuated and Adaptive baseline scripts & CSV metrics | Trains and evaluates PPO agent against same scenarios |

### Open / Assumptions
- Confirm exact Python import path and episode reset strategy between Member 1 and Member 2.

---

## 11. Information & Interface Requirements for Member 2

### Verified Facts Member 2 Can Use Immediately
- **Network file:** `traffic_simulation/network/eco_twin_signals_v2.net.xml`
- **Signal configs:**
  - `traffic_simulation/config/signal_simulation.sumocfg` (`medium_traffic.rou.xml`, `0`–`300` s, default `1.0` s step)
  - `traffic_simulation/config/high_traffic_signals.sumocfg` (`high_traffic.rou.xml`, `0`–`300` s, default `1.0` s step)
- **Target junction ID:** `"A1"`
- **Unique incoming lane IDs:** `A2A1_0` (North), `B1A1_0` (East), `A0A1_0` (South)
- **Green phases:** `0` (`GggrrrGGg`, N–S) and `2` (`rrrGGgGrr`, East)
- **Yellow transition phases:** `1` (`yyyrrrGyy`, `3` s) and `3` (`rrryyyGrr`, `3` s)
- **Timing bounds in XML:** `minDur = 5` s, `maxDur = 50` s, nominal green `duration = 42` s, yellow `duration = 3` s
- **No all-red phase exists** in current XML; `linkIndex="6"` (`A0A1→A1B1`) is `G` in all 4 phases (flagged for safety review).
- **Existing read-only method:** `SignalController.get_traffic_state("A1")` returns:
  ```python
  {
      "junction_id": "A1",
      "vehicle_count": int,
      "waiting_vehicles": int,
      "current_phase": int,   # 0..3
      "signal_state": str,    # 9-char G/g/y/r string
  }
  ```

### Proposed Interface Contract Additions (Pending Confirmation)
- A1 safe action execution method accepting only `action in {0, 1}`.
- A1 extended observation helper (average speed, optional per-lane metrics, queue length if needed).
- A1 CO₂ helper returning `co2_rate_mg_s` and `co2_step_mass_mg`.

### Open / Assumptions (Questions for Member 2)
1. Exact **Gymnasium `observation_space`**: junction totals vs. per-lane (`A2A1_0`, `B1A1_0`, `A0A1_0`)?
2. Queue length definition: halted vehicle count (`getLastStepHaltingNumber`) or physical length in meters?
3. RL **decision interval**: call action every `1` s or every `5` s?
4. **CO₂ boundary**: A1 incoming lanes only, incoming + internal lanes, or whole network?
5. Target traffic scenario (`medium_traffic`, `high_traffic`, or both) and episode length (`300` s or longer)?

---

## 12. Recommended Day 2 Tasks (December 27)

### Prerequisites (Must Be Completed Before Any Implementation)
1. **Member 2 interface confirmation:** Agree on the exact provisional observation vector, per-lane vs. junction-total scope, queue-length definition, decision interval, CO₂ boundary, and target `.sumocfg`/episode length.
2. **Safe transition design approval:** Review and approve the A1 transition state-machine design (including `linkIndex="6"` movement-conflict review, yellow-phase locking, `minDur`/`maxDur` policy, and whether `A1` stays `actuated` or switches to `static`).

> **Hold:** Do **not** modify A1's `actuated` signal program in XML or implement the safe A1 wrapper until both prerequisites above are confirmed and explicitly approved.

### Proposed Follow-Up Tasks (After Prerequisites & Approval)
3. Implement a small, isolated A1 safe RL controller/wrapper (keeping existing `signal_controller.py` and `adaptive_signal_controller.py` intact).
4. Add A1-specific average speed, any confirmed per-lane metrics, and the CO₂ rate/step-mass helper using the active `traci` connection.
5. Add and run a focused smoke test verifying:
   - `action 0` and `action 1` never bypass yellow phases `1` or `3`.
   - Switching requests during yellow are safely ignored/queued.
   - `minDur` and `maxDur` limits are respected.
   - Lane metrics and CO₂ totals do not double-count.
6. Share the verified interface contract and test results with Member 2 for Gymnasium integration.

### Open / Assumptions
- Exact Day 2 execution order depends on when Member 2 confirms the interface requirements and when the `linkIndex="6"` movement-conflict review is resolved.
