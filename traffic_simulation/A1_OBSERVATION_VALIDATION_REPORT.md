# EcoTwin – A1 Observation Validation Report (Day 9)

- **Date:** January 2, 2027
- **Project:** `D:\EcoTwin`
- **Branch:** `member-1-sumo`
- **Module:** Member 1 – Traffic Simulation & Environment (SUMO)
- **Status:** Observation helper implemented and tested (mock + real SUMO) — **no existing files modified**

---

## 1. Objective

Implement and validate a reusable, read-only SUMO/TraCI observation module for junction **`A1`** (`traffic_simulation/scripts/a1_observation.py`) that operates exclusively over an **already active TraCI connection**, so Member 2 can later integrate it with Gymnasium without starting a second SUMO instance.

---

## 2. Files Inspected (Unchanged)

- `traffic_simulation/scripts/signal_controller.py`
- `traffic_simulation/scripts/traffic_monitor.py`
- `traffic_simulation/SUMO_GYMNASIUM_INTERFACE_DRAFT.md`
- `traffic_simulation/SUMO_RL_INTERFACE_IMPLEMENTATION_PLAN.md`
- `traffic_simulation/network/eco_twin_signals_v2.net.xml`

---

## 3. Observation Variables and Units

All measurements cover **only the three unique incoming lanes of junction `A1`**: `A2A1_0` (North), `B1A1_0` (East), and `A0A1_0` (South). **CO₂ is intentionally excluded** from this observation dictionary pending Member 2 confirmation.

| Key | Type | Unit | Notes |
|---|---|---|---|
| `simulation_time_s` | `float` | `s` | Current simulation timestamp |
| `vehicle_count_total` | `int` | vehicles | Sum across the 3 unique incoming lanes (no double-counting) |
| `vehicle_count_per_lane` | `dict[str, int]` | vehicles | Per-lane counts for `A2A1_0`, `B1A1_0`, `A0A1_0` |
| `average_speed_m_s` | `float` | `m/s` | Vehicle-count-weighted mean speed across A1's 3 incoming lanes (`0.0` if empty) |
| `average_speed_per_lane_m_s` | `dict[str, float]` | `m/s` | Per-lane mean speed (`0.0` when lane has no vehicles) |
| `average_waiting_time_s` | `float` | `s` | Mean current waiting time across unique vehicles on A1's 3 incoming lanes (`0.0` if empty) |
| `average_waiting_time_per_lane_s` | `dict[str, float]` | `s` | Per-lane mean current waiting time (`0.0` if empty) |
| `halted_vehicles_total` | `int` | halted vehicles | Sum of stopped vehicles (speed < 0.1 m/s) — **NOT physical queue length in metres** |
| `halted_vehicles_per_lane` | `dict[str, int]` | halted vehicles | Per-lane stopped vehicle count — **NOT physical queue length in metres** |
| `current_phase` | `int` | phase index | Current A1 phase index (`0`–`3`) |
| `signal_state` | `str` | signal string | Current 9-character `G`/`g`/`y`/`r` state string |

---

## 4. TraCI Methods Used

| Measurement | TraCI Method | Installed Docstring Unit / Behavior |
|---|---|---|
| Active session guard | `traci.isLoaded()` | Raises `RuntimeError` if SUMO is not connected |
| Lane verification | `traci.trafficlight.getControlledLanes("A1")` | Verified against `{"A2A1_0", "B1A1_0", "A0A1_0"}` and deduplicated |
| Simulation time | `traci.simulation.getTime()` | Seconds (`s`) |
| Vehicle count | `traci.lane.getLastStepVehicleNumber(lane_id)` | Vehicle count on lane |
| Mean speed | `traci.lane.getLastStepMeanSpeed(lane_id)` | `m/s` (overridden to `0.0` when `count == 0` because SUMO returns lane speed limit on empty lanes) |
| Vehicle IDs | `traci.lane.getLastStepVehicleIDs(lane_id)` | Tuple of vehicle IDs on lane (deduplicated) |
| Current waiting time | `traci.vehicle.getWaitingTime(veh_id)` | Seconds (`s`) spent below `0.1 m/s` since last movement |
| Halted vehicles | `traci.lane.getLastStepHaltingNumber(lane_id)` | Stopped vehicle count (`speed < 0.1 m/s`) |
| Signal phase | `traci.trafficlight.getPhase("A1")` | Active phase index (`0`–`3`) |
| Signal state | `traci.trafficlight.getRedYellowGreenState("A1")` | 9-character signal state string |

---

## 5. Implementation Details

- **Module:** [a1_observation.py](scripts/a1_observation.py)
- **Public function:** `get_a1_observation(junction_id="A1", expected_lanes=("A2A1_0", "B1A1_0", "A0A1_0"))`
- **No lifecycle side effects:** Never calls `traci.start()`, `traci.close()`, `traci.trafficlight.setPhase()`, or `traci.trafficlight.setPhaseDuration()`.
- **No duplicate `SignalController` class:** Focused standalone helper function that can be imported directly by Member 2's Gymnasium environment.
- **Weighted speed:** Computed as `sum(lane_speed * lane_count) / vehicle_count_total` (`0.0` if `vehicle_count_total == 0`).
- **Empty-lane handling:** Returns numeric `0.0` for speed and waiting time when a lane (or all of A1) has zero vehicles.

---

## 6. Test Cases and Results

Test script: [test_a1_observation.py](scripts/test_a1_observation.py)  
Command run: `python traffic_simulation\scripts\test_a1_observation.py` (exit code `0`)

### Mock Tests (Isolated Unit Verification)
| Test Case | Result |
|---|---|
| Empty lanes return `0` / `0.0` (including overriding SUMO's `13.89 m/s` empty-lane limit) without exceptions | **PASS** |
| Never calls `traci.start()`, `traci.close()`, `setPhase()`, or `setPhaseDuration()` | **PASS** |
| Weighted average speed (`(4.0*2 + 10.0*1)/3 = 6.0 m/s`) & waiting time (`(6.0+0.0+3.0)/3 = 3.0 s`) accuracy | **PASS** |
| Inactive TraCI connection (`isLoaded() == False`) raises `RuntimeError` | **PASS** |

---

## 7. Real SUMO Integration Test Results

Executed live headless SUMO using `traffic_simulation/config/signal_simulation.sumocfg`:
- **Steps checked:** `150` real simulation steps (`t = 1.0 s` to `150.0 s`)
- **Empty A1 steps handled cleanly:** `10` (returned `0.0 m/s` and `0.0 s` waiting time)
- **Steps with `vehicle_count_total > 0`:** `140`
- **Steps with `halted_vehicles_total > 0`:** `14`
- **Observed phases:** `[0, 1, 2, 3]`
- **Observed states:** `['GggrrrGGg', 'rrrGGgGrr', 'rrryyyGrr', 'yyyrrrGyy']`
- **Schema, type, non-negativity, sum consistency, and read-only signal checks:** **PASS** on all 150 steps
- **Sample real observation (`t = 67.0 s`):**
  ```python
  {
      "simulation_time_s": 67.0,
      "vehicle_count_total": 4,
      "vehicle_count_per_lane": {"A2A1_0": 3, "B1A1_0": 1, "A0A1_0": 0},
      "average_speed_m_s": 8.247164859958593,
      "average_speed_per_lane_m_s": {
          "A2A1_0": 6.448778379439255,
          "B1A1_0": 13.642324301516608,
          "A0A1_0": 0.0,
      },
      "average_waiting_time_s": 0.25,
      "average_waiting_time_per_lane_s": {
          "A2A1_0": 0.3333333333333333,
          "B1A1_0": 0.0,
          "A0A1_0": 0.0,
      },
      "halted_vehicles_total": 1,
      "halted_vehicles_per_lane": {"A2A1_0": 1, "B1A1_0": 0, "A0A1_0": 0},
      "current_phase": 3,
      "signal_state": "rrryyyGrr",
  }
  ```

---

## 8. Limitations

1. **Halted vehicle count ≠ physical queue length in metres.**
2. **Incoming lanes only:** Excludes internal junction lanes (`:A1_*`), outgoing lanes, and other junctions.
3. **CO₂ excluded:** Not part of the observation dict pending Member 2 confirmation.
4. **No RL action control:** Strictly read-only; safe action switching is not implemented yet.
5. **High-traffic observation test not yet run:** Integration test used `signal_simulation.sumocfg` (`medium_traffic.rou.xml`).

---

## 9. Integration Notes for Member 2

- Call `get_a1_observation()` **after** your Gymnasium `Env` has started SUMO via `traci.start(...)` and advanced via `traci.simulationStep()`.
- Do **not** call `get_a1_observation()` after `traci.close()`.
- Select, normalize, and flatten only the dictionary keys required for your final Gymnasium `observation_space`; keep the rest in `info` if useful for diagnostics.

---

## 10. Unresolved Issues

- **`A1 linkIndex=6` movement safety** remains **UNRESOLVED** (A1 is not yet safety-approved for RL control).
- Final Gymnasium `observation_space` schema, normalization, CO₂ inclusion decision, and episode horizon (`300` s vs. full clearance) remain pending Member 2 confirmation.
- Safe A1 RL action wrapper (`0 → Phase 0`, `1 → Phase 2`, `5` s min green, `3` s yellow) is still pending approval before implementation.
