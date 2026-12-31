# EcoTwin â€“ Reinforcement Learning Module (`rl/`)

**Owner:** Member 2 â€“ AI/ML & Reinforcement Learning Engineer
**Target Junction:** `A1` (modularly extensible to `B0`, `B1`, `C1`)
**Python Environment:** `.venv` (Python 3.14.3 â€” `gymnasium`, `numpy`, `pandas`, `traci`, `sumolib`)

---

## 1. What This Module Does (Beginner Guide)

Think of Reinforcement Learning (RL) like teaching a traffic police officer to manage junction **A1**:

1. **Observe (`obs`)** â€” Look at how busy A1's 3 incoming roads are (vehicles, speed, waiting time, queue length).
2. **Act (`action`)** â€” Choose which green phase to serve next:
   - `0` â†’ Phase 0 (`GggrrrGGg`, Northâ€“South green)
   - `1` â†’ Phase 2 (`rrrGGgGrr`, Eastâ€“West green)
3. **Safety Guard (`signal_safety.py`)** â€” The agent can **never** jump straight to a yellow light or skip yellow clearance. Yellow phases (`3 s`) and minimum green time (`5 s`) are managed automatically.
4. **Reward (`metrics.py`)** â€” Receive a normalized score based on waiting time, throughput, and simulated COâ‚‚ emissions:
   `R = -Î±Â·W_norm + Î²Â·T_norm - Î³Â·C_norm`.
5. **Learn (`agents.py`, `train_ppo.py`)** â€” Train a PPO policy that gradually learns to keep traffic moving and reduce waiting time.

---

## 2. File Structure

```text
rl/
â”œâ”€â”€ __init__.py            # Clean package exports
â”œâ”€â”€ config.py              # Junction configs (A1, B0, B1, C1), RewardConfig, EnvConfig, PPOConfig
â”œâ”€â”€ signal_safety.py       # Safe greenâ†’yellowâ†’green state machine + tlLogic auditor
â”œâ”€â”€ metrics.py             # A1Metrics, reward calculation, DashboardTelemetrySnapshot schema
â”œâ”€â”€ traffic_backend.py     # MockTrafficBackend (offline) + SumoTraCIBackend (real SUMO)
â”œâ”€â”€ env.py                 # EcoTwinSignalEnv (Gymnasium API compliant)
â”œâ”€â”€ agents.py              # Random, Fixed-Time, Adaptive, and standalone NumPy PPO agent
â”œâ”€â”€ train_ppo.py           # Reproducible PPO training script (runs in .venv today)
â”œâ”€â”€ train_sb3_ppo.py       # Optional Stable-Baselines3 PPO script (Python 3.10â€“3.12)
â”œâ”€â”€ evaluate.py            # Multi-seed comparison: Fixed-Time vs Adaptive vs Random vs PPO
â””â”€â”€ README.md              # This guide
```

---

## 3. Running Commands (Windows PowerShell)

Always run from the EcoTwin repository root (`C:\Users\ashit\Downloads\EcoTwin`).

### Run Automated Tests (18 tests)
```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```
Expected: `Ran 18 tests ... OK` (includes Gymnasium `check_env` compatibility check).

### Train the PPO Agent (Offline Mock Backend)
```powershell
.venv\Scripts\python.exe -m rl.train_ppo --junction A1 --scenario high --timesteps 7200 --seed 42
```
Outputs saved to (gitignored):
- `models/ppo_a1_high.npz` and `models/ppo_a1_high_meta.json`
- `outputs/rl/ppo_training_episodes_a1_high.csv`
- `outputs/rl/ppo_training_updates_a1_high.csv`
- `outputs/rl/ppo_training_summary_a1_high.json`

### Evaluate and Compare Controllers
```powershell
.venv\Scripts\python.exe -m rl.evaluate --junction A1 --scenario high --episodes 5 --base-seed 100 --model-path models/ppo_a1_high.npz
```
Outputs saved to (gitignored):
- `outputs/rl/controller_episodes_a1_high.csv`
- `outputs/rl/controller_comparison_a1_high.csv`
- `outputs/rl/sample_telemetry_a1_high.json`

### Optional: Stable-Baselines3 PPO (only if PyTorch + SB3 are installed)
```powershell
python -m rl.train_sb3_ppo --junction A1 --scenario high --timesteps 20000
```

---

## 4. Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'rl'` | Running outside repo root or directly as a script path | Run from `EcoTwin` root using `-m rl.train_ppo` |
| `RuntimeError: Blocked SUMO startup ... linkIndex=6` | Safety gate protecting unverified A1 signal program | Resolve `linkIndex=6` with Member 1 in SUMO network before live deployment |
| `sumo` not found / `SUMO_HOME` empty | SUMO binary is not installed locally | Use default `MockTrafficBackend` offline; install SUMO 1.29.0 when network allows |
| `stable-baselines3 is not installed` | `.venv` uses Python 3.14 without PyTorch/SB3 | Use `.venv\Scripts\python.exe -m rl.train_ppo` (pure NumPy PPO) |

---

## 5. Important Honesty & Limitations

- Local **SUMO is not installed** on this machine; all executed training and evaluation results are tagged `data_source="mock"` and come from the deterministic `MockTrafficBackend` surrogate simulator.
- `SumoTraCIBackend` is implemented and unit-tested against a **mocked TraCI interface**; live SUMO execution must be run once SUMO 1.29.0 is installed and Member 1 confirms the `linkIndex=6` safety issue.
- Do **not** claim real-world or SUMO emission reductions until real SUMO experiments are executed and verified.
