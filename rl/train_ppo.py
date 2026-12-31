"""Reproducible PPO training script for EcoTwin junction A1.

Runs natively with `.venv` (NumPy + Gymnasium + Pandas). By default trains on
`MockTrafficBackend` and tags all outputs with `data_source="mock"` so offline
pipeline results are never mistaken for real SUMO results.

Usage (Windows PowerShell):
    .venv\\Scripts\\python.exe -m rl.train_ppo --scenario high --timesteps 7200
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd

from rl.agents import NumpyPPOAgent
from rl.config import EnvConfig, PPOConfig
from rl.env import EcoTwinSignalEnv


def train_ppo(
    scenario: str = "high",
    total_timesteps: int = 7200,
    seed: int = 42,
    output_dir: str | Path = "outputs/rl",
    model_dir: str | Path = "models",
    junction_id: str = "A1",
) -> Dict[str, object]:
    """Train NumpyPPOAgent on EcoTwinSignalEnv and save weights + training log."""
    env_config = EnvConfig(junction_id=junction_id, seed=seed)
    ppo_config = PPOConfig(total_timesteps=total_timesteps, seed=seed)

    env = EcoTwinSignalEnv(config=env_config, scenario=scenario)
    agent = NumpyPPOAgent(
        obs_dim=env.observation_space.shape[0],
        action_dim=env.action_space.n,
        obs_scale=env.observation_space.high,
        config=ppo_config,
    )

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    mdl_path = Path(model_dir)
    mdl_path.mkdir(parents=True, exist_ok=True)

    obs, _ = env.reset(seed=seed)
    ep_reward = 0.0
    ep_len = 0
    ep_idx = 0
    steps_done = 0
    update_idx = 0

    episode_logs: List[Dict[str, object]] = []
    update_logs: List[Dict[str, object]] = []

    while steps_done < total_timesteps:
        rollout_obs = []
        rollout_actions = []
        rollout_log_probs = []
        rollout_rewards = []
        rollout_values = []
        rollout_dones = []

        rollout_limit = min(ppo_config.rollout_steps, total_timesteps - steps_done)
        for _ in range(rollout_limit):
            action, log_prob, value = agent.act(obs, deterministic=False)
            next_obs, reward, terminated, truncated, _ = env.step(action)
            done = bool(terminated or truncated)

            rollout_obs.append(obs.copy())
            rollout_actions.append(action)
            rollout_log_probs.append(log_prob)
            rollout_rewards.append(reward)
            rollout_values.append(value)
            rollout_dones.append(done)

            obs = next_obs
            ep_reward += reward
            ep_len += 1
            steps_done += 1

            if done:
                ep_idx += 1
                episode_logs.append(
                    {
                        "episode": ep_idx,
                        "timesteps": steps_done,
                        "episode_reward": round(ep_reward, 4),
                        "episode_length": ep_len,
                        "scenario": scenario,
                        "data_source": env.backend.data_source,
                    }
                )
                obs, _ = env.reset(seed=seed + ep_idx)
                ep_reward = 0.0
                ep_len = 0

        _, _, last_val = agent.act(obs, deterministic=False)
        advantages, returns = agent.compute_gae(
            rewards=np.asarray(rollout_rewards, dtype=np.float64),
            values=np.asarray(rollout_values, dtype=np.float64),
            dones=np.asarray(rollout_dones, dtype=np.float64),
            last_value=last_val,
        )
        losses = agent.update(
            obs_batch=np.asarray(rollout_obs, dtype=np.float64),
            actions_batch=np.asarray(rollout_actions, dtype=np.int64),
            old_log_probs_batch=np.asarray(rollout_log_probs, dtype=np.float64),
            advantages_batch=advantages,
            returns_batch=returns,
        )
        update_idx += 1
        update_logs.append({"update": update_idx, "timesteps": steps_done, **losses})

    env.close()

    weights_path = agent.save(mdl_path, prefix=f"ppo_{junction_id.lower()}_{scenario}")
    ep_csv = out_path / f"ppo_training_episodes_{junction_id.lower()}_{scenario}.csv"
    upd_csv = out_path / f"ppo_training_updates_{junction_id.lower()}_{scenario}.csv"
    summary_json = out_path / f"ppo_training_summary_{junction_id.lower()}_{scenario}.json"

    ep_df = pd.DataFrame(episode_logs)
    upd_df = pd.DataFrame(update_logs)
    ep_df.to_csv(ep_csv, index=False)
    upd_df.to_csv(upd_csv, index=False)

    first_5_mean = float(ep_df["episode_reward"].head(5).mean()) if not ep_df.empty else 0.0
    last_5_mean = float(ep_df["episode_reward"].tail(5).mean()) if not ep_df.empty else 0.0

    summary: Dict[str, object] = {
        "junction_id": junction_id,
        "scenario": scenario,
        "data_source": env.backend.data_source,
        "seed": seed,
        "total_timesteps": steps_done,
        "episodes_completed": len(episode_logs),
        "updates_completed": len(update_logs),
        "first_5_episodes_mean_reward": round(first_5_mean, 4),
        "last_5_episodes_mean_reward": round(last_5_mean, 4),
        "model_path": str(weights_path),
        "episodes_csv": str(ep_csv),
        "updates_csv": str(upd_csv),
    }
    summary_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Train EcoTwin NumPy PPO agent.")
    parser.add_argument("--junction", default="A1", choices=["A1", "B0", "B1", "C1"])
    parser.add_argument("--scenario", default="high", choices=["low", "medium", "high"])
    parser.add_argument("--timesteps", type=int, default=7200)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", default="outputs/rl")
    parser.add_argument("--model-dir", default="models")
    args = parser.parse_args()

    summary = train_ppo(
        scenario=args.scenario,
        total_timesteps=args.timesteps,
        seed=args.seed,
        output_dir=args.output_dir,
        model_dir=args.model_dir,
        junction_id=args.junction,
    )
    print("\n===== PPO TRAINING COMPLETE =====")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
