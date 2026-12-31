# Five-Day Git Commit Plan (Branch: `feature/rl-agent`)

All development is already **completed locally today** and left **uncommitted and unpushed**.
Use the plan below over the next five days purely to review, stage, commit, and push in clean, logical milestones.

> **Reminder:** Verify `git branch` shows `feature/rl-agent` before staging anything.

---

## Day 1 â€“ Environment Foundation

**Files to stage:**
- `rl/__init__.py`
- `rl/config.py`
- `rl/env.py`
- `tests/test_env.py`

**Suggested commit message:**
```text
feat(rl): implement modular A1 Gymnasium environment and junction configs
```

**Dependencies:** None (foundation commit).

---

## Day 2 â€“ Signal Safety & SUMOâ€“TraCI Integration

**Files to stage:**
- `rl/signal_safety.py`
- `rl/traffic_backend.py`
- `tests/test_signal_safety.py`
- `tests/test_sumo_backend.py`

**Suggested commit message:**
```text
feat(rl): add safe signal transition guard and SUMO TraCI backend
```

**Dependencies:** Depends on Day 1 (`rl/config.py`, `rl/metrics.py`).
*(Note: stage `rl/metrics.py` with Day 1 if you want every individual commit to be runnable in isolation.)*

---

## Day 3 â€“ Reward Function & RL Agents

**Files to stage:**
- `rl/metrics.py`
- `rl/agents.py`
- `rl/train_ppo.py`
- `rl/train_sb3_ppo.py`
- `tests/test_reward_and_agents.py`

**Suggested commit message:**
```text
feat(rl): implement normalized reward function, baselines, and PPO trainer
```

**Dependencies:** Depends on Day 1â€“2.

---

## Day 4 â€“ Controller Evaluation & Telemetry Schema

**Files to stage:**
- `rl/evaluate.py`
- `tests/test_telemetry_schema.py`

**Suggested commit message:**
```text
feat(rl): add multi-seed controller evaluation and telemetry schema tests
```

**Dependencies:** Depends on Day 3 (`rl/agents.py`, `rl/metrics.py`).

---

## Day 5 â€“ Final Documentation & Integration Notes

**Files to stage:**
- `rl/README.md`
- `docs/RL_ENVIRONMENT_DESIGN.md`
- `docs/RL_REWARD_DESIGN.md`
- `docs/RL_INTEGRATION_INTERFACE.md`
- `docs/FIVE_DAY_COMMIT_PLAN.md`

**Suggested commit message:**
```text
docs(rl): document A1 RL design, reward function, interface, and usage
```

**Dependencies:** Depends on Days 1â€“4.

---

## Recommended Safe Workflow (Per Day)

```powershell
git status
git add <files-for-that-day>
git commit -m "<suggested-message>"
git push origin feature/rl-agent
```

*(Keep `models/` and `outputs/` out of Git â€” they are already ignored in `.gitignore`.)*
