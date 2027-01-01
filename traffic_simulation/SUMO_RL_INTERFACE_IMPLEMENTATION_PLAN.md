# EcoTwin – SUMO-Side RL Interface Implementation Plan (Day 8)

- **Date:** January 1, 2027
- **Project:** `D:\EcoTwin`
- **Branch:** `member-1-sumo`
- **Module:** Member 1 – Traffic Simulation & Environment (SUMO)
- **Status:** Technical design & interface preparation only — **NOT implemented and NOT safety-approved**

> **Status Notice:** No existing Python scripts, XML networks, route files, SUMO configs, or Member 2 files were modified. Do **not** begin RL training or signal-program edits until Member 2 confirms the interface and `A1 linkIndex=6` safety is resolved.

---

## 1. Objective

Prepare a clear, implementation-ready **SUMO-side Python interface plan** connecting EcoTwin's existing SUMO simulation (`eco_twin_signals_v2.net.xml`, junction `A1`) to Member 2's Gymnasium Reinforcement Learning environment through a **single active TraCI connection**, while keeping ownership, safety rules, observations, CO₂ metrics, and reset/cleanup behavior unambiguous.

---

## 2. Existing SUMO Components

### Verified Reusable Components (Do Not Duplicate)

| Component | Path | Reusable? | Notes |
|---|---|---|---|
| **Network XML** | `network/eco_twin_signals_v2.net.xml` | **Yes** | Contains `A1` (`type="actuated"`, `programID="0"`, 4 phases, `incLanes`: `A2A1_0`, `B1A1_0`, `A0A1_0`). Keep untouched as baseline. |
| **SUMO configs** | `config/signal_simulation.sumocfg` (medium, `150` veh), `config/high_traffic_signals.sumocfg` (high, `300` veh) | **Yes** | Both reference `eco_twin_signals_v2.net.xml`, `<begin="0"/>`, `<end="300"/>`, default step length `1.0` s. |
| **`SignalController` (read methods)** | `scripts/signal_controller.py` | **Yes (reads only)** | Does **not** call `traci.start()`/`traci.close()`. `get_traffic_state("A1")` safely reads deduplicated vehicle count, halted count, phase, and state string from an active TraCI session. |
| **Lane verification & CO₂ logic** | `scripts/co2_emission_monitor.py` | **Logic reusable** | `verify_incoming_lanes()` prevents double-counting; `rate_mg_s * traci.simulation.getDeltaT()` converts `mg/s` rate to `mg` mass. Do **not** invoke `run_monitor()` inside Gymnasium because it starts its own SUMO instance. |

### Existing Components NOT Suitable for Direct RL Use
- `SignalController.change_phase()` — calls `traci.trafficlight.setPhase()` directly and can **bypass yellow transitions** or select yellow phases `1`/`3`.
- `AdaptiveSignalController` (`scripts/adaptive_signal_controller.py`) — heuristic green-extension baseline across all 4 junctions; keep separate for benchmark comparison.
- Standalone scripts (`traffic_monitor.py`, `signal_monitor.py`, `signal_performance_comparison.py`) — each starts and closes its own SUMO instance.

### Missing Components Still Needed (Future Implementation)
1. A **separate A1 safe signal-transition wrapper** (enforcing `Discrete(2)`, `5` s min green, `3` s yellow, yellow lock, and single-controller ownership).
2. A **read-only A1 observation helper** adding A1-specific average speed, average waiting time, and per-lane halted vehicle counts.
3. A **read-only A1 CO₂ helper** operating on the active TraCI session (separating rate `mg/s` from step mass `mg` and accumulated mass `mg`).
4. Optional **explicit episode cutoff (`300` s)** support for fair RL vs. baseline comparisons.
5. Focused **unit/smoke tests** verifying safety transitions, reset/cleanup, and non-double-counting.

---

## 3. Proposed Interface Architecture

```text
Member 2: Gymnasium Env (owns episode loop, reward, PPO)
   │
   │  reset() / step(action in {0, 1}) / close()
   ▼
Member 1: Proposed SUMO-Side A1 Interface Adapter (single TraCI session)
   ├── Lifecycle guard  (start once if not loaded; safe close on error/reset)
   ├── Safe A1 controller (0 → Phase 0, 1 → Phase 2; 5 s min green, 3 s yellow)
   ├── A1 observation reader (incoming lanes: A2A1_0, B1A1_0, A0A1_0)
   └── A1 CO₂ helper (mg/s rate & mg step/episode mass)
   │
   ▼
Single SUMO Process (TraCI, step_length = 1.0 s)
```

---

## 4. Observation Interface (Junction A1)

> **Provisional Notice:** Final Gymnasium `observation_space` structure and normalization remain pending Member 2's confirmation. **Halted vehicle count is NOT physical queue length in metres.** **CO₂ remains an evaluation or reward metric initially** unless Member 2 confirms otherwise.

| Observation Variable | TraCI Method / Existing Source | Units | Already Implemented? | Additional Implementation Required? |
|---|---|---|---|---|
| **Vehicle count at A1** | `SignalController.get_traffic_state("A1")` → `sum(traci.lane.getLastStepVehicleNumber(l))` over `set(getControlledLanes("A1"))` | vehicles (count) | **Yes** (junction total) | Optional: per-lane breakdown (`A2A1_0`, `B1A1_0`, `A0A1_0`) |
| **Average vehicle speed at A1** | `traci.lane.getLastStepMeanSpeed(l)` or mean `traci.vehicle.getSpeed(v)` for vehicles on A1's 3 incoming lanes | m/s (or km/h via `* 3.6`) | **No** (network-wide only in `traffic_monitor.py`) | **Yes** — add A1-specific speed calculation (handle empty lanes cleanly) |
| **Waiting time at A1** | `traci.vehicle.getWaitingTime(v)` averaged across unique vehicles on A1's 3 incoming lanes | seconds (s) | **No** (network-wide only in existing scripts) | **Yes** — add A1-specific average current waiting time |
| **Halted vehicles / queue info per incoming lane** | `traci.lane.getLastStepHaltingNumber(l)` for each of `A2A1_0`, `B1A1_0`, `A0A1_0` | halted vehicles per lane (count, **not metres**) | **Partial** (junction total only in `SignalController`) | **Yes** — expose per-lane counts; confirm if physical length in metres is ever needed |
| **Current A1 signal phase** | `SignalController.get_traffic_state("A1")` → `traci.trafficlight.getPhase("A1")` | phase index (`0`–`3`) | **Yes** | Optional: numeric/one-hot encoding if requested by Member 2 |
| **Current signal state** | `SignalController.get_traffic_state("A1")` → `traci.trafficlight.getRedYellowGreenState("A1")` | 9-char `G`/`g`/`y`/`r` string | **Yes** | None (keep in info/debug dict unless Member 2 encodes it) |
| **CO₂ emission info** *(eval / reward metric initially)* | `traci.lane.getCO2Emission(l)` (`mg/s`); step mass = `rate * traci.simulation.getDeltaT()` (`mg`) | `mg/s` (rate) and `mg` (mass) | **Partial** (implemented in standalone `co2_emission_monitor.py`, not as an active-session helper) | **Yes** — extract read-only helper for active TraCI session |

---

## 5. Action Interface (Proposed — Not Implemented)

- **Proposed action space:** `Discrete(2)`
  - **`Action 0` → A1 green phase `0`** (`GggrrrGGg`, North–South)
  - **`Action 1` → A1 green phase `2`** (`rrrGGgGrr`, East + always-green `linkIndex=6`)
- **Enforced SUMO-side timing & safety rules:**
  - Minimum green duration: **`5` seconds**.
  - Yellow clearance duration: **`3` seconds** (must complete fully before entering the opposite green).
  - Transition sequences: **`0 → 1 (3 s) → 2`** and **`2 → 3 (3 s) → 0`**.
  - **No direct RL selection of yellow phases `1` or `3`.**
  - **No interruption of an active yellow transition.**
  - RL decision interval (proposed): **`5` simulation seconds** (distinct from `min_green = 5` s — e.g., a `5` s interval containing `3` s yellow + `2` s new green leaves only `2` s of green elapsed, so `min_green` must still be enforced independently).
- **Handling actions received during restricted windows:**
  - **During active yellow (`phase in (1, 3)`):** Ignore any new switch request; finish remaining yellow seconds and complete transition to the already-committed target green phase.
  - **Before minimum green elapses (`green_elapsed_s < 5`):** Ignore the switch request (recommended deterministic policy, pending Member 2 confirmation) and keep the current green phase until the next decision step.
  - **Invalid actions (outside `{0, 1}` or `bool`):** Raise `ValueError` immediately rather than passing unsafe values to TraCI.
  - **Phase-type check:** Always inspect explicit phase index (`0`/`2` vs. `1`/`3`), **never** `"Gg"` substring matching (because `linkIndex=6` is `G` in all 4 phases).

---

## 6. Reset Workflow (Pseudocode)

```text
function reset(config_path, seed=None):
    if traci_connection_is_active():
        close_sumo_safely()          # Prevent duplicate SUMO instances

    start_single_sumo(config_path, seed=seed)
    verify_a1_incoming_lanes(("A2A1_0", "B1A1_0", "A0A1_0"))
    read step_length_s = traci.simulation.getDeltaT()

    reset controller state:
        current_phase = traci.trafficlight.getPhase("A1")
        target_green_phase = current_phase if current_phase in (0, 2) else None
        green_elapsed_s = 0.0
        yellow_elapsed_s = 0.0
        episode_co2_mg = 0.0
        lane_co2_mg = {lane: 0.0 for lane in A1_INCOMING_LANES}

    initial_obs = collect_a1_observation()
    return initial_obs, diagnostic_info
```

*(Note: Member 2 determines the exact Gymnasium `reset()` signature, seeding convention, and return formatting.)*

---

## 7. Step Workflow (Pseudocode)

```text
function step(action):
    validate action in {0, 1} and not isinstance(action, bool)
    desired_green = 0 if action == 0 else 2

    interval_co2_mg = 0.0
    action_status = "held"

    # Evaluate request against safety state machine before advancing
    if current_phase in (1, 3):
        action_status = "ignored_during_yellow"
    elif desired_green == current_phase:
        action_status = "kept_same_green"
    elif green_elapsed_s < MIN_GREEN_S:          # 5.0 s
        action_status = "ignored_min_green"
    else:
        start_yellow_transition(current_phase -> yellow_phase, target=desired_green)
        action_status = "started_yellow_transition"

    # Advance SUMO by RL decision interval (proposed: 5 steps of 1.0 s)
    for each 1-step in decision_interval:
        if horizon_reached() or no_expected_vehicles():
            break
        traci.simulationStep()
        advance_controller_timers(step_length_s)
        if in_yellow and yellow_elapsed_s >= YELLOW_DURATION_S:   # 3.0 s
            enter_target_green_phase(target_green_phase)
        step_rates, step_co2_mg = collect_a1_co2_step(step_length_s)
        interval_co2_mg += step_co2_mg
        accumulate episode_co2_mg and lane_co2_mg

    next_obs = collect_a1_observation()
    terminated = is_agreed_episode_horizon_reached()   # e.g., 300 s vs. clearance (TBD)
    reward_metrics = { ...waiting, halted, speed, interval_co2_mg... }
    info = { action_status, current_phase, sim_time_s, episode_co2_mg, ... }

    return next_obs, reward_metrics, terminated, info
```

*(Note: Member 2 owns the final Gymnasium `(obs, reward, terminated, truncated, info)` contract and reward formula.)*

---

## 8. TraCI Connection Ownership

- **Single active instance rule:** Exactly **one** SUMO process runs per episode.
- **Lifecycle owner:** Member 2's Gymnasium `Env` triggers `reset()`, `step()`, and `close()` (calling the Member 1 adapter).
- **Guard against duplicate instances:** Before calling `traci.start(...)`, always check `traci.isLoaded()`. If an active session already exists, either cleanly close it during `reset()` or raise a clear error — never launch a second SUMO instance blindly.
- **Single-controller guarantee:** Only the RL safe wrapper may command `A1` during an RL episode. Never run `AdaptiveSignalController` or uncontrolled actuation alongside it.

---

## 9. Error Handling and Cleanup

- Wrap SUMO startup and stepping in `try ... except ... finally`.
- On `TraCIException`, `KeyboardInterrupt`, or invalid configuration errors:
  - Always check `if traci.isLoaded(): traci.close()` in `finally` to prevent orphaned `sumo.exe` processes.
  - Reset internal controller timers/state so a subsequent `reset()` starts cleanly.
- Raise explicit exceptions (`ValueError` for invalid actions or lane mismatches; `FileNotFoundError` for missing `.sumocfg`; `RuntimeError` if TraCI is not connected when `step()` is called).
- Avoid spamming `print(...)` on every step during PPO training (use structured `info` dicts or optional debug flag).

---

## 10. Team Responsibilities

| Area | Member 1 (SUMO / Simulation) | Member 2 (Gymnasium / RL) |
|---|---|---|
| Network, routes, `.sumocfg` | Owns files & baseline scenarios | Consumes agreed config path |
| Safe A1 signal controller | Implements `Discrete(2)` safe transition wrapper | Passes validated actions `{0, 1}` |
| Observations & CO₂ helper | Provides read-only A1 metrics & CO₂ (`mg/s`, `mg`) | Builds `observation_space`, normalizes features |
| Episode loop & reward | Documents horizon & returns raw metrics | Owns Gymnasium API, reward formula, PPO training |
| Safety & baseline runs | Maintains `actuated` / `adaptive` baselines & safety review | Evaluates PPO against same horizon & seed |

---

## 11. Unresolved Safety Concerns

- **`A1 linkIndex=6` (`A0A1_0 → A1B1_0`, right turn) remains `UNRESOLVED`:**
  - Verified in `eco_twin_signals_v2.net.xml`: stays **`G`** in all four phases (`0`, `1`, `2`, `3`) with `response="000000000"` and `foes="000100010"`.
  - Potential conflicts with permissive foes `linkIndex=1` (`A2A1_0 → A1B1_0` left turn) and `linkIndex=5` (`B1A1_0 → A1B1_0` U-turn) merging into the single lane `A1B1_0`.
  - **A1 RL control is NOT safety-approved.** The proposed interface design blocks direct yellow bypasses in software, but does **not** resolve the XML movement-conflict question.
- **No all-red clearance phase** exists in the current XML.
- **`actuated` vs. externally controlled A1 program:** Existing `actuated` program must be preserved as baseline; RL should use a separate externally controlled sequence once approved.

---

## 12. Implementation Sequence (After Approvals Only)

1. **Resolve prerequisites:** Complete `A1 linkIndex=6` movement-conflict review and confirm Member 2's open decisions (Section 13).
2. **Decide A1 signal program strategy** (preserve `actuated` baseline; approve separate external program if needed).
3. **Implement A1 safe signal controller** as a new module (keeping `signal_controller.py` and `adaptive_signal_controller.py` untouched).
4. **Add read-only A1 observation & CO₂ helpers** operating on the active TraCI session (including optional `max_sim_time_s` horizon support).
5. **Write unit/smoke tests** verifying `0→1→2`, `2→3→0`, `5` s min green, `3` s yellow lock, invalid actions, no double-counting, and clean error cleanup.
6. **Integrate with Member 2's Gymnasium `Env`** and run a short sanity rollout before full PPO training.

---

## 13. Questions Requiring Member 2's Confirmation

1. **Exact observation vector:** Which of the 7 candidate variables go into `observation_space` vs. `info`? Junction totals or per-lane (`A2A1_0`, `B1A1_0`, `A0A1_0`)?
2. **Queue metric:** Confirm halted vehicle count per lane is sufficient (vs. physical queue length in metres).
3. **CO₂ usage:** Confirm CO₂ stays an evaluation/reward metric (not an observation feature) and confirm incoming-lane boundary (`A2A1_0`, `B1A1_0`, `A0A1_0`).
4. **Early-action policy:** When a switch arrives during `min_green < 5` s or active yellow, confirm **ignore** vs. queue for later.
5. **Episode termination horizon:** Confirm strict **`300` s cutoff** (recommended for fair comparison — since `24.92%` of normal and `40.28%` of high-traffic CO₂ occurs after `300` s) vs. full vehicle clearance.
6. **Decision interval & units:** Confirm `5` s decision interval, speed units (`m/s` vs. `km/h`), and waiting-time definition.
7. **Import/packaging convention:** Confirm how Member 2's Gymnasium module will import Member 1's helpers.
