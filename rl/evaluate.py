"""Fair multi-seed controller evaluation and comparison for EcoTwin.

Compares:
  1. Fixed-Time baseline (`FixedTimeAgent`)
  2. Experimental Adaptive rule-based baseline (`AdaptiveRuleAgent`)
  3. Random sanity baseline (`RandomAgent`)
  4. Trained PPO agent (`NumpyPPOAgent`, if checkpoint exists)

Saves:
  - Per-episode CSV
  - Aggregated comparison CSV (mean & std across seeds)
  - Sample dashboard-ready JSON telemetry trace

Usage (Windows PowerShell):
    .venv\\Scripts\\python.exe -m rl.evaluate --scenario high --episodes 5
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd

from rl.agents import (
    AdaptiveRuleAgent,
    BaseAgent,
    FixedTimeAgent,
    NumpyPPOAgent,
    RandomAgent,
)
from rl.config import EnvConfig
from rl.env import EcoTwinSignalEnv


def run_episode(
    env: EcoTwinSignalEnv,
    agent: BaseAgent,
    seed: int,
) -> tuple[Dict[str, object], List[Dict[str, object]]]:
    """Execute one evaluation episode and return summary metrics + telemetry."""
    agent.reset()
    obs, info = env.reset(seed=seed)

    total_reward = 0.0
    total_throughput = 0
    total_co2_g = 0.0
    waiting_samples: List[float] = []
    speed_samples: List[float] = []
    queue_samples: List[int] = []

    done = False
    while not done:
        action = agent.select_action(obs, info)
        obs, reward, terminated, truncated, info = env.step(action)
        tel = info["telemetry"]

        total_reward += reward
        total_throughput += int(tel["throughput_veh"])
        total_co2_g += float(tel["co2_emissions_g"])
        waiting_samples.append(float(tel["waiting_time_s"]))
        speed_samples.append(float(tel["average_speed_kmh"]))
        queue_samples.append(int(tel["queue_length"]))
        done = bool(terminated or truncated)

    summary: Dict[str, object] = {
        "controller": agent.name,
        "seed": seed,
        "data_source": env.backend.data_source,
        "total_reward": round(total_reward, 4),
        "avg_waiting_time_s": round(float(np.mean(waiting_samples)), 4),
        "avg_speed_kmh": round(float(np.mean(speed_samples)), 4),
        "avg_queue_length": round(float(np.mean(queue_samples)), 4),
        "max_queue_length": int(np.max(queue_samples)),
        "total_throughput_veh": int(total_throughput),
        "total_co2_g": round(total_co2_g, 4),
    }
    return summary, env.get_episode_history()


def evaluate_controllers(
    scenario: str = "high",
    episodes: int = 5,
    base_seed: int = 100,
    junction_id: str = "A1",
    model_path: str | Path | None = None,
    output_dir: str | Path = "outputs/rl",
) -> pd.DataFrame:
    """Evaluate all available controllers across identical scenario seeds."""
    env = EcoTwinSignalEnv(config=EnvConfig(junction_id=junction_id), scenario=scenario)
    agents: List[BaseAgent] = [
        FixedTimeAgent(green_duration_steps=8),
        AdaptiveRuleAgent(),
        RandomAgent(seed=base_seed),
    ]

    if model_path is not None and Path(model_path).exists():
        agents.append(NumpyPPOAgent.load(model_path))

    all_rows: List[Dict[str, object]] = []
    sample_telemetry: List[Dict[str, object]] = []

    for agent in agents:
        for ep_idx in range(episodes):
            seed = base_seed + ep_idx
            summary, history = run_episode(env, agent, seed=seed)
            all_rows.append(summary)
            if agent.name == agents[-1].name and ep_idx == 0:
                sample_telemetry = history

    env.close()

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    episodes_df = pd.DataFrame(all_rows)
    episodes_csv = out_path / f"controller_episodes_{junction_id.lower()}_{scenario}.csv"
    episodes_df.to_csv(episodes_csv, index=False)

    agg_df = (
        episodes_df.groupby(["controller", "data_source"], as_index=False)
        .agg(
            mean_reward=("total_reward", "mean"),
            std_reward=("total_reward", "std"),
            mean_waiting_time_s=("avg_waiting_time_s", "mean"),
            mean_speed_kmh=("avg_speed_kmh", "mean"),
            mean_queue_length=("avg_queue_length", "mean"),
            mean_throughput_veh=("total_throughput_veh", "mean"),
            mean_co2_g=("total_co2_g", "mean"),
        )
        .round(3)
    )
    summary_csv = out_path / f"controller_comparison_{junction_id.lower()}_{scenario}.csv"
    agg_df.to_csv(summary_csv, index=False)

    telemetry_path = out_path / f"sample_telemetry_{junction_id.lower()}_{scenario}.json"
    telemetry_path.write_text(
        json.dumps(sample_telemetry, indent=2), encoding="utf-8"
    )

    return agg_df


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate EcoTwin controllers.")
    parser.add_argument("--junction", default="A1", choices=["A1", "B0", "B1", "C1"])
    parser.add_argument("--scenario", default="high", choices=["low", "medium", "high"])
    parser.add_argument("--episodes", type=int, default=5)
    parser.add_argument("--base-seed", type=int, default=100)
    parser.add_argument("--model-path", default="models/ppo_a1_high.npz")
    parser.add_argument("--output-dir", default="outputs/rl")
    args = parser.parse_args()

    agg_df = evaluate_controllers(
        scenario=args.scenario,
        episodes=args.episodes,
        base_seed=args.base_seed,
        junction_id=args.junction,
        model_path=args.model_path,
        output_dir=args.output_dir,
    )
    print(f"\n===== CONTROLLER COMPARISON ({args.junction}, {args.scenario}, {args.episodes} seeds) =====")
    print(agg_df.to_string(index=False))


if __name__ == "__main__":
    main()
