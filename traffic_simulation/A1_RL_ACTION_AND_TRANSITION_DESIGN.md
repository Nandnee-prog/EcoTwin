# EcoTwin – A1 RL Action Mapping and Safe Signal Transition Design (Day 7)

- **Date:** January 1, 2027
- **Project:** `D:\EcoTwin`
- **Branch:** `member-1-sumo`
- **Module:** Member 1 – Traffic Simulation & Environment (SUMO)
- **Status:** Design document only — **NOT implemented and NOT safety-approved**

> **Important Status Notice:** Every action mapping, transition rule, and timing decision below is **PROPOSED**. No existing Python scripts, XML networks, route files, signal programs, or Member 2 files were modified. **Junction `A1` is NOT yet approved for RL control** because `A1 linkIndex=6` remains unresolved.

---

## 1. Purpose

Define a clear, safety-aware **design specification** for how Member 2's `Discrete(2)` Reinforcement Learning agent should interact with junction `A1` through a future SUMO-side transition wrapper, while preserving existing controllers and flagging unresolved traffic-safety concerns.

### Files Inspected (Unchanged)
- `traffic_simulation/network/eco_twin_signals_v2.net.xml`
- `traffic_simulation/scripts/signal_controller.py`
- `traffic_simulation/scripts/adaptive_signal_controller.py`
- `traffic_simulation/SIGNAL_MOVEMENT_SAFETY_REVIEW.md`
- `traffic_simulation/SUMO_GYMNASIUM_INTERFACE_DRAFT.md`

---

## 2. Existing A1 Signal Configuration (Verified)

From `traffic_simulation/network/eco_twin_signals_v2.net.xml` (lines 360–365):

```xml
<tlLogic id="A1" type="actuated" programID="0" offset="0">
    <phase duration="42" state="GggrrrGGg" minDur="5" maxDur="50"/>
    <phase duration="3"  state="yyyrrrGyy"/>
    <phase duration="42" state="rrrGGgGrr" minDur="5" maxDur="50"/>
    <phase duration="3"  state="rrryyyGrr"/>
</tlLogic>
```

| Phase | State String | Duration (s) | `minDur` (s) | `maxDur` (s) | Type |
|---:|---|---:|---:|---:|---|
| `0` | `GggrrrGGg` | `42` | `5` | `50` | **Green** (North–South `A2A1`, `A0A1` active; East `B1A1` red) |
| `1` | `yyyrrrGyy` | `3` | — | — | **Yellow** (`A2A1`, `A0A1` straight/U-turn yellow; `linkIndex=6` stays `G`) |
| `2` | `rrrGGgGrr` | `42` | `5` | `50` | **Green** (East `B1A1` active; `linkIndex=6` stays `G`; other N–S red) |
| `3` | `rrryyyGrr` | `3` | — | — | **Yellow** (`B1A1` yellow; `linkIndex=6` stays `G`) |

- **All-red clearance phase:** **None** exists in the current XML.
- **Unique incoming lanes:** `A2A1_0` (North), `B1A1_0` (East), `A0A1_0` (South).

---

## 3. Proposed RL Action Mapping (Proposed — Not Implemented)

| RL Action | Target A1 Green Phase | State String | Movement Summary |
|---:|---:|---|---|
| **`Action 0`** | **Phase `0`** | `GggrrrGGg` | North–South green |
| **`Action 1`** | **Phase `2`** | `rrrGGgGrr` | East green (plus always-green `linkIndex=6`) |

- **Hard restriction:** The RL agent operates on `Discrete(2)` only and **must never directly select yellow phases `1` or `3`**.
- **Mapping validation:** Reject any action outside `{0, 1}` (including `bool`, floats, negative integers, or raw phase indices `2`/`3`).

---

## 4. Green and Yellow Transition Sequences (Proposed)

| Current Phase | Requested Action | Target Phase | Required Transition Sequence |
|---:|---:|---:|---|
| `0` (Green N–S) | `0` | `0` | Stay in Phase `0` (no yellow needed) |
| `0` (Green N–S) | `1` | `2` | **`0 → 1` (yellow, `3` s) → `2`** |
| `2` (Green East) | `1` | `2` | Stay in Phase `2` (no yellow needed) |
| `2` (Green East) | `0` | `0` | **`2 → 3` (yellow, `3` s) → `0`** |
| `1` (Yellow) | `0` or `1` | `2` (in progress) | **Complete Phase `1` (`3` s), then enter Phase `2`** |
| `3` (Yellow) | `0` or `1` | `0` (in progress) | **Complete Phase `3` (`3` s), then enter Phase `0`** |

- **Yellow clearance duration:** **`3` seconds** (must finish completely before entering the next green phase).
- **Phase-type detection rule:** Always check **explicit phase index** (`phase in (0, 2)` for green, `phase in (1, 3)` for yellow). **Never** check `"Gg"` in `signal_state` because `linkIndex=6` is `G` in all four phases.

---

## 5. Minimum Green Enforcement (Proposed)

- **Minimum green duration:** **`5` seconds** (aligned with `minDur="5"` in `eco_twin_signals_v2.net.xml`).
- **Tracking elapsed green time:** Track time spent in the current green phase (via internal wrapper state synchronized with `traci.trafficlight.getSpentDuration("A1")` or simulation-time delta).
- **If a switch action arrives before `5` seconds of green have elapsed:**
  - Do **not** switch immediately to yellow.
  - Hold the current green phase until elapsed green time reaches at least `5` s.
  - Recommended deterministic policy (pending Member 2 confirmation): **ignore** the premature switch request and wait for the next RL decision step (rather than silently queueing stale actions).

---

## 6. RL Decision Scheduling (Proposed)

It is important to distinguish **RL decision interval** from **minimum green duration**:

| Concept | Proposed Value | Meaning |
|---|---:|---|
| **Simulation step length ($\Delta t$)** | `1` s | One `traci.simulationStep()` call (physics, CO₂, and signal timer advance). |
| **Yellow clearance duration** | `3` s | Fixed safety clearance interval during Phase `1` or Phase `3`. |
| **Minimum green duration** | `5` s | Safety/stability floor: minimum time a green phase must stay active before switching is allowed. |
| **RL decision interval** | `5` s | Control frequency: how often the Gymnasium environment queries the PPO agent for a new action. |

Even when both are `5` s, they serve **different purposes** and must be enforced **independently**:
- A `5` s decision interval **does not** automatically guarantee `5` s of green after a `3` s yellow phase (e.g., if a `5` s RL step includes `3` s yellow + `2` s new green, only **`2` s** of green have elapsed when the next decision arrives!).
- Therefore, the SUMO-side wrapper **must still enforce `min_green >= 5` s** independently of the RL decision cadence.

---

## 7. Unsafe Transition Prevention (Proposed)

A future SUMO-side transition wrapper should guarantee all 7 safeguards:

1. **Enforce minimum green time (`5` s)** before allowing any green → yellow transition.
2. **Complete the full `3` s yellow phase** (`1` or `3`) before entering the destination green phase (`2` or `0`).
3. **Prevent direct yellow selection** by exposing only `Discrete(2)` actions (`0`, `1`).
4. **Prevent interrupting an ongoing yellow transition** — lock out switch requests while in Phase `1` or `3`.
5. **Handle early switch requests safely** — reject/ignore (not crash or bypass) requests received before `min_green` elapses.
6. **Eliminate direct green-to-green jumps** — never expose `SignalController.change_phase("A1", phase)` (which calls `traci.trafficlight.setPhase()` directly) to the RL agent.
7. **Single-controller guarantee** — verify only one controller commands `A1` during an episode (never run `AdaptiveSignalController` or uncontrolled actuation alongside the RL wrapper).

### Does `signal_controller.py` Need a Separate Safe Transition Helper? (Verified Finding)
- **Yes (recommended).** Existing `SignalController.change_phase()` calls `traci.trafficlight.setPhase(junction_id, phase)` directly without checking current phase, yellow clearance, or minimum green duration.
- **Preservation rule:** Do **not** alter `signal_controller.py` now. When approved later, create a **separate** helper module/class (e.g., `a1_safe_signal_controller.py`) that reuses `SignalController`'s read-only methods (or queries the shared TraCI session) and encapsulates the safe state machine.

---

## 8. Controller Ownership (Proposed)

- **Member 1 (SUMO):** Owns the A1 safe transition wrapper, phase-index validation, yellow/min-green state machine, A1 incoming-lane observations, and CO₂ helper.
- **Member 2 (Gymnasium / RL):** Owns the single SUMO process (`start`, `step`, `reset`, `close`), calls the wrapper with `action in {0, 1}`, and handles reward calculation and PPO training.
- **Existing `actuated` program preservation:** Keep `<tlLogic id="A1" type="actuated" programID="0">` untouched in `eco_twin_signals_v2.net.xml` as the baseline. For RL episodes, investigate a **separate** externally controlled program/config so internal actuation never competes with RL decisions.

---

## 9. Unresolved Movement Safety Concerns (`A1 linkIndex=6`)

### Verified Evidence (From `eco_twin_signals_v2.net.xml` & Day 3 Review)
- **Movement:** `A0A1_0` → `A1B1_0` (South → East right turn, `dir="r"`, `via=":A1_6_0"`, connection `state="O"`).
- **State across all 4 phases:** `G`, `G`, `G`, `G` (protected priority green in phases `0`, `1`, `2`, and `3`).
- **`<request index="6">`:** `response="000000000"` (yields to none), `cont="0"`, `foes="000100010"`.

### Potential Conflicts
Two permissive (`g`/`y`, connection `state="o"`) foe movements merge into the **same single outgoing lane (`A1B1_0`)**:
- **`linkIndex=1`:** `A2A1_0` → `A1B1_0` (N → E left turn) — `g` in phase `0`, `y` in phase `1`.
- **`linkIndex=5`:** `B1A1_0` → `A1B1_0` (E U-turn) — `g` in phase `2`, `y` in phase `3`.

### Missing Information
1. Runtime collision/emergency-braking/teleport check in SUMO under `medium_traffic.rou.xml` and `high_traffic.rou.xml` (e.g., `--collision.action warn --collision.check-junctions`).
2. Route-file check showing how many vehicles actually perform `linkIndex=1` and `linkIndex=5`.
3. Visual `sumo-gui` inspection of merging behavior and potential spillback on `A1B1_0`.
4. Team engineering decision on whether keeping an always-green right turn without channelization/all-red is acceptable for EcoTwin.

### Safety Status: **UNRESOLVED**
A `G` character in the signal string alone does **not** prove the movement is safe. Further movement-level safety analysis and team sign-off are required before approving A1 for RL control.

---

## 10. Implementation Recommendations (Future — After Approval Only)

1. Implement a **separate** A1 safe RL controller class (do not modify `signal_controller.py` or `adaptive_signal_controller.py`).
2. Drive the wrapper step-by-step on every `1` s `traci.simulationStep()` using explicit state variables: `target_green_phase`, `in_yellow`, `yellow_elapsed_s`, `green_elapsed_s`.
3. Enforce `min_green = 5` s and `yellow_duration = 3` s via explicit phase indices (`0`/`1`/`2`/`3`).
4. Add unit/smoke tests verifying:
   - `0 → 1 → 2` and `2 → 3 → 0` never skip yellow.
   - Yellow phases cannot be interrupted early.
   - Invalid actions (`-1`, `2`, `3`, `True`, `1.5`) raise `ValueError`.
   - Early switches before `5` s green are held safely.
5. Keep stdout logging quiet/optional during PPO training.

---

## 11. Conditions Required Before RL Integration

All items below must be completed and approved **before** implementing the wrapper or running RL training on `A1`:

1. **Resolve `A1 linkIndex=6` safety status** (runtime collision check + foe-movement demand check + team decision).
2. **Confirm `actuated` vs. separate externally controlled A1 program** (do not overwrite the baseline `actuated` program).
3. **Confirm final Member 2 interface contract:** observation vector, decision interval (`5` s), early-action policy (ignore vs. queue), CO₂ boundary, and uniform episode cutoff (`300` s vs. full clearance).
4. **Explicit user approval** to create the new safe wrapper module and smoke tests.
