"""Optional Stable-Baselines3 PPO training script for EcoTwin.

Use this script on an environment where PyTorch and `stable-baselines3` are
installed (typically Python 3.10-3.12). In `.venv` (Python 3.14.3 without
PyTorch/SB3), use `rl/train_ppo.py` instead.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from rl.config import EnvConfig
from rl.env import EcoTwinSignalEnv


def main() -> None:
    parser = argparse.ArgumentParser(description="Train EcoTwin PPO agent with Stable-Baselines3.")
    parser.add_argument("--junction", default="A1", choices=["A1", "B0", "B1", "C1"])
    parser.add_argument("--scenario", default="high", choices=["low", "medium", "high"])
    parser.add_argument("--timesteps", type=int, default=20000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--model-dir", default="models")
    args = parser.parse_args()

    try:
        from stable_baselines3 import PPO
    except ImportError as exc:
        raise SystemExit(
            "stable-baselines3 is not installed in this Python environment. "
            "Either install it on Python 3.10-3.12 (`pip install stable-baselines3`) "
            "or run the standalone NumPy PPO trainer: `python -m rl.train_ppo`."
        ) from exc

    env = EcoTwinSignalEnv(
        config=EnvConfig(junction_id=args.junction, seed=args.seed),
        scenario=args.scenario,
    )
    model = PPO(
        "MlpPolicy",
        env,
        learning_rate=3e-4,
        n_steps=240,
        batch_size=64,
        gamma=0.99,
        seed=args.seed,
        verbose=1,
    )
    model.learn(total_timesteps=args.timesteps)

    out_dir = Path(args.model_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    save_path = out_dir / f"sb3_ppo_{args.junction.lower()}_{args.scenario}"
    model.save(str(save_path))
    env.close()
    print(f"Saved SB3 PPO model to {save_path}.zip")


if __name__ == "__main__":
    main()
