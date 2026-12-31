# EcoTwin RL Environment Design (`A1` Primary, Multi-Junction Ready)

## 1. Grounding in Member 1's Network

All signal phase strings, link counts, speed limits, and incoming lane IDs were read directly (read-only) from Member 1's branch `origin/member-1-sumo`:
- `traffic_simulation/network/eco_twin_signals_v2.net.xml`
- `traffic_simulation/scripts/signal_controller.py`
- `traffic_simulation/scripts/adaptive_signal_controller.py`
- `traffic_simulation/output/scenario_comparison.csv`
- `traffic_simulation/output/signal_performance_comparison.csv`

> **Note:** The two markdown documents mentioned in the project brief (`INTEGRATION_READINESS_REPORT.md` and `SUMO_GYMNASIUM_INTERFACE_DRAFT.md`) were **not present** on `origin/member-1-sumo` or the current branch at audit time.

## 2. Observation Space (`Box(4,)`, `float32`)

A1-specific, deduplicated over the **3 unique incoming lanes** (`A2A1_0`, `B1A1_0`, `A0A1_0`).
*(In SUMO, `traci.trafficlight.getControlledLanes("A1")` returns **9 entries** because each lane has 3 turning movements â€” deduplicating with `set(...)` prevents triple-counting vehicles.)*

| Index | Metric | Unit | Range | Source in SUMO |
|---|---|---|---|---|
| 0 | `vehicle_count` | veh | `[0, 60]` | Unique vehicle IDs across incoming lanes |
| 1 | `average_speed_kmh` | km/h | `[0, 60]` | Mean `traci.vehicle.getSpeed(vid) * 3.6` |
| 2 | `average_waiting_time_s` | s | `[0, 180]` | Mean `traci.vehicle.getWaitingTime(vid)` |
| 3 | `queue_length` | veh | `[0, 60]` | Sum `traci.lane.getLastStepHaltingNumber(lane)` |

## 3. Action Space (`Discrete(2)`)

| Action | Meaning | SUMO Phase Index | Signal State String | Min/Max Green |
|---|---|---|---|---|
| `0` | First green phase (NS + right turn) | `0` | `GggrrrGGg` | `5 s / 50 s` |
| `1` | Second green phase (EW + right turn) | `2` | `rrrGGgGrr` | `5 s / 50 s` |

Yellow transitions are **never** exposed as RL actions:
- `0 â†’ 2` automatically inserts phase `1` (`yyyrrrGyy`, `3 s`).
- `2 â†’ 0` automatically inserts phase `3` (`rrryyyGrr`, `3 s`).
- Switching is blocked by `SafeSignalTransitionManager` until `min_green_seconds = 5.0` has elapsed.

## 4. Verified `linkIndex=6` Movement-Safety Concern

From `eco_twin_signals_v2.net.xml`, junction `A1`'s `<tlLogic>` is:

```xml
<tlLogic id="A1" type="actuated" programID="0" offset="0">
    <phase duration="42" state="GggrrrGGg" minDur="5" maxDur="50"/>
    <phase duration="3"  state="yyyrrrGyy"/>
    <phase duration="42" state="rrrGGgGrr" minDur="5" maxDur="50"/>
    <phase duration="3"  state="rrryyyGrr"/>
</tlLogic>
```

Static audit findings (`rl/signal_safety.py`):
- **`linkIndex=6`** (`A0A1 â†’ A1B1`, right turn) stays **`'G'`** in **all 4 phases**, including yellow phases `1` and `3`.
- Junction `<request index="6" foes="000100010">` shows conflicts with `linkIndex=1` (`A2A1 â†’ A1B1` left turn, `'g'` in phase 0) and `linkIndex=5` (`B1A1 â†’ A1B1` U-turn, `'g'` in phase 2).
- `B0` (`linkIndex=3`) and `C1` (`linkIndex=0`) have similar always-green links; `B1` is clean (`is_fully_verified=True`).
- **Safety gate:** `SumoTraCIBackend` blocks live SUMO startup on unverified junctions unless `allow_unverified_safety=True` is explicitly passed for supervised debugging.

## 5. Multi-Junction Expansion (`B0`, `B1`, `C1`)

All four signalized junctions are already defined in `rl/config.py` (`DEFAULT_JUNCTION_CONFIGS`). Expanding from A1 to B0/B1/C1 requires only changing `EnvConfig(junction_id="B1")` for single-junction runs, or wrapping multiple `EcoTwinSignalEnv` instances in a coordinator for multi-agent RL later.
