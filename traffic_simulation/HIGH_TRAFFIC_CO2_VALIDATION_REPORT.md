# EcoTwin – High-Traffic CO₂ Validation Report (Day 6)

- **Date:** December 31, 2026
- **Project:** `D:\EcoTwin`
- **Branch:** `member-1-sumo`
- **Module:** Member 1 – Traffic Simulation & Environment (SUMO)
- **Status:** High-traffic monitoring executed and validated — **no existing scripts, XML, route, config, or Day 4/5 files modified**

> **Important Scope Disclaimer:** All CO₂ values in this report are **simulated estimates** produced by SUMO's default vehicle emission model for the **three incoming lanes of junction `A1` only** (`A2A1_0`, `B1A1_0`, `A0A1_0`). They are **not** real-world tailpipe measurements and **not** whole-network emissions.

---

## 1. Objective

1. Run the existing `co2_emission_monitor.run_monitor()` logic (unmodified) on the high-traffic signal scenario (`high_traffic_signals.sumocfg`).
2. Save results separately to `traffic_simulation/output/high_traffic_co2_emissions.csv`.
3. Independently validate numerical integrity, monotonicity, summation, and integration accuracy.
4. Compare normal (`medium_traffic.rou.xml`) and high-traffic (`high_traffic.rou.xml`) results accurately — explicitly separating fixed `t <= 300.0` s totals from full-clearance totals.

---

## 2. Configuration Used

| Scenario | `.sumocfg` File | Network | Route File | Demand | Depart Range | Config `<end>` | Step Length |
|---|---|---|---|---:|---|---:|---:|
| **Normal (Day 4–5)** | `signal_simulation.sumocfg` | `eco_twin_signals_v2.net.xml` | `medium_traffic.rou.xml` | `150` vehicles (`0` flows) | `0.0–298.0` s | `300` s | `1.0` s (default) |
| **High-Traffic (Day 6)** | `high_traffic_signals.sumocfg` | `eco_twin_signals_v2.net.xml` | `high_traffic.rou.xml` | `300` vehicles (`0` flows) | `0.0–299.0` s | `300` s | `1.0` s (default) |

- Output file created: [high_traffic_co2_emissions.csv](output/high_traffic_co2_emissions.csv)
- Existing script reused unmodified: [co2_emission_monitor.py](scripts/co2_emission_monitor.py) (`run_monitor(config_file=..., output_file=...)`)

---

## 3. Measurement Method

- **Single headless SUMO instance** via `sumolib.checkBinary("sumo")` and TraCI, closed safely in `try ... finally` (`if traci.isLoaded(): traci.close()`).
- **Lanes monitored (deduplicated, verified against `set(traci.trafficlight.getControlledLanes("A1"))`):**
  - `A2A1_0` (North incoming lane to `A1`)
  - `B1A1_0` (East incoming lane to `A1`)
  - `A0A1_0` (South incoming lane to `A1`)
- **Emission rate:** `traci.lane.getCO2Emission(lane_id)` (`mg/s`).
- **Step mass:** `rate_mg_s × traci.simulation.getDeltaT()` (`mg`, with `step_length_s = 1.0` s).
- **Accumulation:** Tracked independently per lane and summed as `A1_total_co2_accumulated_mg`.

---

## 4. Validation Results (High-Traffic CSV)

- **SUMO execution:** Completed cleanly (exit code `0`); all `300` vehicles departed and cleared the network by `t = 716.0` s.
- **Recorded rows:** `716` (`1.0` s → `716.0` s, uniform timestamp delta `1.0` s, unique `step_length_s = [1.0]`).

| Validation Check | Result |
|---|---|
| Missing / blank values | `0` |
| Non-numeric values | `0` |
| Non-finite values (`NaN` / `inf`) | `0` |
| Negative values | `0` |
| Cumulative decreases (`A2A1_0`, `B1A1_0`, `A0A1_0`, `A1_total`) | `0` for all 4 columns |
| Non-zero emission steps (`A2A1_0` / `B1A1_0` / `A0A1_0` / `A1_total`) | `507` / `515` / `460` / `633` of `716` |
| Max single-step integration error (`mg`) | `0.000100` (all 3 lanes) |
| Max cumulative integration error (`mg`) | `A2A1_0`: `0.001000` · `B1A1_0`: `0.001000` · `A0A1_0`: `0.001300` |
| Max `A1_total` rate sum error (`mg/s`) | `0.000100` |
| Max `A1_total` accumulated sum error (`mg`) | `0.000100` |
| Double-counting check | Passed (`verify_incoming_lanes` matched exact 3 unique lanes) |

All rounding discrepancies are consistent with 4-decimal CSV formatting (`<= 0.0013 mg` across `716` steps). No lane reported zero emissions throughout the simulation.

### High-Traffic Accumulated CO₂ Totals (A1 Incoming Lanes Only)

| Scope | At `t = 300.0` s (mg) | Full Clearance at `t = 716.0` s (mg) | Full Clearance (g) |
|---|---:|---:|---:|
| `A2A1_0` (North) | `2,980,546.1310` | `4,722,336.5208` | `4,722.3365` |
| `B1A1_0` (East) | `2,583,325.4930` | `5,052,227.1976` | `5,052.2272` |
| `A0A1_0` (South) | `2,191,423.0553` | `3,210,517.3474` | `3,210.5173` |
| **A1 Total** | **`7,755,294.6793`** | **`12,985,081.0659`** | **`12,985.0811`** |

---

## 5. Normal vs. High-Traffic Comparison

> **Fairness note:** The two runs have **different simulation durations** (`447.0` s vs. `716.0` s) and **different vehicle counts** (`150` vs. `300`). Full-clearance totals must **not** be treated as equal-duration comparisons. Both full-clearance and duration-matched (`t = 300.0` s) values are shown below.

### Full-Clearance Metrics (Different Durations — Not Directly Equivalent)

| Metric | Normal (`medium_traffic`) | High (`high_traffic`) |
|---|---:|---:|
| Vehicle demand | `150` | `300` |
| Recorded steps / duration | `447` steps (`447.0` s) | `716` steps (`716.0` s) |
| `A2A1_0` total (mg) | `1,651,948.8237` | `4,722,336.5208` |
| `B1A1_0` total (mg) | `1,999,570.4191` | `5,052,227.1976` |
| `A0A1_0` total (mg) | `1,113,914.8756` | `3,210,517.3474` |
| **A1 total (mg)** | **`4,765,434.1183`** | **`12,985,081.0659`** |
| **A1 total (g)** | **`4,765.4341`** | **`12,985.0811`** |

### Emission Rates (Averaged Over Each Run's Recorded Steps)

| Lane / Scope | Normal Avg Rate (`mg/s`) | High Avg Rate (`mg/s`) | Normal Peak Rate (`mg/s`) | High Peak Rate (`mg/s`) |
|---|---:|---:|---:|---:|
| `A2A1_0` | `3,695.6350` | `6,595.4421` | `20,027.2187` | `29,288.6834` |
| `B1A1_0` | `4,473.3119` | `7,056.1832` | `23,113.6088` | `31,952.2227` |
| `A0A1_0` | `2,491.9796` | `4,483.9628` | `19,724.5478` | `27,598.3847` |
| **A1 Total** | **`10,660.9264`** | **`18,135.5881`** | **`30,901.7940`** | **`58,722.6390`** |

### Equal-Duration Snapshot (`t = 300.0` s)

| Scope | Normal at `300.0` s (mg) | High at `300.0` s (mg) |
|---|---:|---:|
| `A2A1_0` | `1,294,944.4474` | `2,980,546.1310` |
| `B1A1_0` | `1,456,862.4210` | `2,583,325.4930` |
| `A0A1_0` | `825,867.3985` | `2,191,423.0553` |
| **A1 Total** | **`3,577,674.2669`** | **`7,755,294.6793`** |

*(Observed pattern for these specific route files and signal settings: high traffic produced higher A1 incoming-lane CO₂ totals and rates, though this reflects the specific demand, congestion/idling, and signal timing of these two runs rather than a universal law.)*

---

## 6. Simulation Duration

- Because `co2_emission_monitor.py` loops on `while traci.simulation.getMinExpectedNumber() > 0:`, both runs continued past the `.sumocfg` `<end value="300"/>` until all departed vehicles left the network.
- **Normal (`medium_traffic`):** `447.0` s total; **`1,187,759.8514 mg` (`24.92%`)** of total A1 CO₂ was emitted after `t = 300.0` s (`52` vehicles still active at `300.0` s).
- **High (`high_traffic`):** `716.0` s total; **`5,229,786.3866 mg` (`40.28%`)** of total A1 CO₂ was emitted after `t = 300.0` s (`185` vehicles still active, `1` still buffered at `300.0` s).
- For fair comparisons against future `300` s RL episodes, all compared controllers must use the **exact same termination cutoff**.

---

## 7. Limitations

1. **Simulated estimates only:** Based on SUMO's default emission model, not real-world sensors.
2. **Spatial boundary:** Only the three A1 incoming lanes (`A2A1_0`, `B1A1_0`, `A0A1_0`) are measured; internal (`:A1_*`), outgoing, and network-wide lanes are excluded.
3. **Horizon mismatch:** Full-clearance runs (`447` s / `716` s) exceed the proposed `300` s RL episode duration.
4. **Different route demand:** `high_traffic.rou.xml` has `300` vehicles vs. `150` in `medium_traffic.rou.xml`, and `A2A1_0`/`B1A1_0`/`A0A1_0` route distributions may differ across scenarios.

---

## 8. Final Conclusion

- **CO₂ monitoring validated under high traffic:** `co2_emission_monitor.py` executed cleanly on `high_traffic_signals.sumocfg` without code modification and passed all integrity, monotonicity, summation, integration, and deduplication checks (`<= 0.0013 mg` rounding tolerance).
- **Key readiness finding:** Over **40%** of high-traffic A1 CO₂ occurs after `t = 300.0` s. Agreeing on a uniform episode cutoff (`300` s strict vs. full clearance) is required before comparing Baseline, Adaptive, and RL CO₂ metrics.
