# EcoTwin RL Reward Function Design

## 1. Formula

At every RL decision interval (`delta_time = 5 s`), the environment computes:

$$R = -\alpha \cdot W_{\text{norm}} + \beta \cdot T_{\text{norm}} - \gamma \cdot C_{\text{norm}}$$

Where each term is normalized to roughly `[0, 1]` and clipped to `[0, 5]`:

| Symbol | Raw Metric | Unit | Normalization Scale | Weight | Sign |
|---|---|---|---|---|---|
| $W$ | Mean waiting time on A1 incoming lanes | seconds (s) | `60.0 s` | `α = 0.45` | Negative (minimize delay) |
| $T$ | Vehicles exiting A1 incoming lanes during step | vehicles (veh) | `10.0 veh` | `β = 0.35` | Positive (maximize flow) |
| $C$ | Simulated CO₂ emitted on A1 incoming lanes during step | grams (g) | `150.0 g` | `γ = 0.20` | Negative (penalize emissions) |

## 2. Why Normalization Matters

Without normalization, raw CO₂ (tens to hundreds of grams) would drown out throughput (0–10 vehicles) and waiting time (0–60 s). Dividing by each metric's reference scale puts all three objectives on the same dimensionless scale before applying the weights `α + β + γ = 1.0`.

## 3. Weight Rationale

- **`α = 0.45` (Waiting time):** Primary congestion driver; directly addresses Member 1's finding that waiting time increased slightly in the experimental adaptive run.
- **`β = 0.35` (Throughput):** Rewards clearing vehicles through the intersection rather than keeping queues static.
- **`γ = 0.20` (CO₂ emissions):** Encourages smoother flow and lower idling. In SUMO, `traci.vehicle.getCO2Emission(vid)` returns **`mg/s`**, which `SumoTraCIBackend` divides by `1000.0` to obtain grams.

## 4. Important Emission Caveat

CO₂ metrics in EcoTwin represent **simulated vehicle emission estimates** (or synthetic surrogate estimates when running `MockTrafficBackend`). They do **not** represent real-world atmospheric CO₂ concentration or validated pollution dispersion.
