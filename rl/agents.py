"""Baseline controllers and standalone NumPy PPO agent for EcoTwin.

Includes:
  - `RandomAgent`: Uniform random action selection (sanity baseline).
  - `FixedTimeAgent`: Alternates green phases on a fixed timer (baseline signal control).
  - `AdaptiveRuleAgent`: Rule-based controller inspired by Member 1's
    `AdaptiveSignalController` (extends green when waiting/queue is high,
    switches when congestion builds up or max green is reached).
  - `NumpyPPOAgent`: Clean, self-contained Proximal Policy Optimization (PPO)
    agent implemented purely in NumPy (actor-critic, GAE, clipped surrogate,
    entropy bonus, Adam optimizer, checkpoint save/load). Runs natively on
    Python 3.14 without requiring PyTorch or Stable-Baselines3.
"""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

from rl.config import PPOConfig


class BaseAgent(ABC):
    """Common interface for all traffic signal control agents."""

    name: str = "base"

    def reset(self) -> None:
        """Reset any internal agent state at the start of an episode."""
        return None

    @abstractmethod
    def select_action(self, obs: np.ndarray, info: Dict[str, object] | None = None) -> int:
        """Return green-phase action (0 or 1) given current observation."""


class RandomAgent(BaseAgent):
    """Selects action 0 or 1 uniformly at random."""

    name: str = "Random"

    def __init__(self, seed: int = 42) -> None:
        self._rng = np.random.default_rng(seed)

    def select_action(self, obs: np.ndarray, info: Dict[str, object] | None = None) -> int:
        return int(self._rng.integers(0, 2))


class FixedTimeAgent(BaseAgent):
    """Mimics a conventional fixed-time traffic signal controller.

    Alternates between phase 0 and phase 1 every `green_duration_steps`
    decision intervals (e.g., 8 steps * 5 s = 40 s green, close to SUMO's 42 s).
    """

    name: str = "Fixed-Time"

    def __init__(self, green_duration_steps: int = 8) -> None:
        if green_duration_steps <= 0:
            raise ValueError("green_duration_steps must be positive.")
        self.green_duration_steps = green_duration_steps
        self._steps_in_current = 0
        self._current_action = 0

    def reset(self) -> None:
        self._steps_in_current = 0
        self._current_action = 0

    def select_action(self, obs: np.ndarray, info: Dict[str, object] | None = None) -> int:
        if self._steps_in_current >= self.green_duration_steps:
            self._current_action = 1 - self._current_action
            self._steps_in_current = 0
        self._steps_in_current += 1
        return self._current_action


class AdaptiveRuleAgent(BaseAgent):
    """Rule-based adaptive baseline modeled after Member 1's AdaptiveSignalController.

    Uses waiting time and queue length observations to hold a green phase up to
    `max_green_steps`, then switches when minimum green has elapsed and queues
    indicate congestion.
    """

    name: str = "Adaptive"

    def __init__(
        self,
        min_green_steps: int = 2,
        max_green_steps: int = 10,
        queue_switch_threshold: float = 10.0,
        waiting_switch_threshold_s: float = 12.0,
    ) -> None:
        self.min_green_steps = min_green_steps
        self.max_green_steps = max_green_steps
        self.queue_switch_threshold = queue_switch_threshold
        self.waiting_switch_threshold_s = waiting_switch_threshold_s
        self._steps_in_current = 0
        self._current_action = 0

    def reset(self) -> None:
        self._steps_in_current = 0
        self._current_action = 0

    def select_action(self, obs: np.ndarray, info: Dict[str, object] | None = None) -> int:
        # obs = [vehicle_count, average_speed_kmh, average_waiting_time_s, queue_length]
        waiting_s = float(obs[2])
        queue_len = float(obs[3])

        must_switch = self._steps_in_current >= self.max_green_steps
        can_switch = self._steps_in_current >= self.min_green_steps
        congested = (
            queue_len >= self.queue_switch_threshold
            or waiting_s >= self.waiting_switch_threshold_s
        )

        if must_switch or (can_switch and congested):
            self._current_action = 1 - self._current_action
            self._steps_in_current = 0

        self._steps_in_current += 1
        return self._current_action


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits, axis=-1, keepdims=True)
    exp = np.exp(shifted)
    return exp / np.sum(exp, axis=-1, keepdims=True)


class _AdamOptimizer:
    """Minimal Adam optimizer for a dictionary of NumPy parameter arrays."""

    def __init__(self, params: Dict[str, np.ndarray], lr: float, beta1: float = 0.9, beta2: float = 0.999, eps: float = 1e-8) -> None:
        self.lr = lr
        self.beta1 = beta1
        self.beta2 = beta2
        self.eps = eps
        self.t = 0
        self.m: Dict[str, np.ndarray] = {k: np.zeros_like(v) for k, v in params.items()}
        self.v: Dict[str, np.ndarray] = {k: np.zeros_like(v) for k, v in params.items()}

    def step(self, params: Dict[str, np.ndarray], grads: Dict[str, np.ndarray], max_grad_norm: float) -> None:
        total_sq = sum(float(np.sum(g * g)) for g in grads.values())
        norm = float(np.sqrt(total_sq))
        scale = min(1.0, max_grad_norm / (norm + 1e-8))

        self.t += 1
        for k in params:
            g = grads[k] * scale
            self.m[k] = self.beta1 * self.m[k] + (1.0 - self.beta1) * g
            self.v[k] = self.beta2 * self.v[k] + (1.0 - self.beta2) * (g * g)
            m_hat = self.m[k] / (1.0 - self.beta1 ** self.t)
            v_hat = self.v[k] / (1.0 - self.beta2 ** self.t)
            params[k] -= self.lr * m_hat / (np.sqrt(v_hat) + self.eps)


class NumpyPPOAgent(BaseAgent):
    """Self-contained Proximal Policy Optimization (PPO) actor-critic agent."""

    name: str = "PPO (NumPy)"

    def __init__(
        self,
        obs_dim: int,
        action_dim: int,
        obs_scale: np.ndarray,
        config: PPOConfig | None = None,
    ) -> None:
        self.obs_dim = int(obs_dim)
        self.action_dim = int(action_dim)
        self.obs_scale = np.maximum(np.asarray(obs_scale, dtype=np.float64), 1e-6)
        self.config = config or PPOConfig()
        self._rng = np.random.default_rng(self.config.seed)

        h = self.config.hidden_dim
        self.params: Dict[str, np.ndarray] = {
            "pi_w1": self._rng.normal(0.0, np.sqrt(1.0 / obs_dim), size=(obs_dim, h)),
            "pi_b1": np.zeros(h, dtype=np.float64),
            "pi_w2": self._rng.normal(0.0, 0.01, size=(h, action_dim)),
            "pi_b2": np.zeros(action_dim, dtype=np.float64),
            "v_w1": self._rng.normal(0.0, np.sqrt(1.0 / obs_dim), size=(obs_dim, h)),
            "v_b1": np.zeros(h, dtype=np.float64),
            "v_w2": self._rng.normal(0.0, 0.01, size=(h, 1)),
            "v_b2": np.zeros(1, dtype=np.float64),
        }
        self._optimizer = _AdamOptimizer(self.params, lr=self.config.learning_rate)

    def _normalize_obs(self, obs: np.ndarray) -> np.ndarray:
        return np.asarray(obs, dtype=np.float64) / self.obs_scale

    def _forward_policy(self, x: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        h = np.tanh(x @ self.params["pi_w1"] + self.params["pi_b1"])
        logits = h @ self.params["pi_w2"] + self.params["pi_b2"]
        return h, _softmax(logits)

    def _forward_value(self, x: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        h = np.tanh(x @ self.params["v_w1"] + self.params["v_b1"])
        val = (h @ self.params["v_w2"] + self.params["v_b2"]).squeeze(-1)
        return h, val

    def act(self, obs: np.ndarray, deterministic: bool = False) -> Tuple[int, float, float]:
        """Return (action, log_prob, state_value) for rollout collection."""
        x = self._normalize_obs(obs)[None, :]
        _, probs = self._forward_policy(x)
        _, value = self._forward_value(x)
        probs_1d = probs[0]
        if deterministic:
            action = int(np.argmax(probs_1d))
        else:
            action = int(self._rng.choice(self.action_dim, p=probs_1d))
        log_prob = float(np.log(probs_1d[action] + 1e-8))
        return action, log_prob, float(value[0])

    def select_action(self, obs: np.ndarray, info: Dict[str, object] | None = None) -> int:
        action, _, _ = self.act(obs, deterministic=True)
        return action

    def compute_gae(
        self,
        rewards: np.ndarray,
        values: np.ndarray,
        dones: np.ndarray,
        last_value: float,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Compute Generalized Advantage Estimates (GAE) and value targets."""
        n = len(rewards)
        advantages = np.zeros(n, dtype=np.float64)
        gae = 0.0
        for t in reversed(range(n)):
            next_val = last_value if t == n - 1 else values[t + 1]
            mask = 1.0 - float(dones[t])
            delta = rewards[t] + self.config.gamma * next_val * mask - values[t]
            gae = delta + self.config.gamma * self.config.gae_lambda * mask * gae
            advantages[t] = gae
        returns = advantages + values
        return advantages, returns

    def update(
        self,
        obs_batch: np.ndarray,
        actions_batch: np.ndarray,
        old_log_probs_batch: np.ndarray,
        advantages_batch: np.ndarray,
        returns_batch: np.ndarray,
    ) -> Dict[str, float]:
        """Perform PPO clipped surrogate updates over collected rollout buffer."""
        x_all = self._normalize_obs(obs_batch)
        actions = np.asarray(actions_batch, dtype=np.int64)
        old_lp = np.asarray(old_log_probs_batch, dtype=np.float64)
        adv = np.asarray(advantages_batch, dtype=np.float64)
        adv = (adv - adv.mean()) / (adv.std() + 1e-8)
        ret = np.asarray(returns_batch, dtype=np.float64)

        n = len(actions)
        eps = self.config.clip_epsilon
        batch_size = min(self.config.batch_size, n)

        policy_losses: List[float] = []
        value_losses: List[float] = []
        entropies: List[float] = []

        for _ in range(self.config.update_epochs):
            perm = self._rng.permutation(n)
            for start in range(0, n, batch_size):
                idx = perm[start : start + batch_size]
                xb = x_all[idx]
                ab = actions[idx]
                old_lpb = old_lp[idx]
                advb = adv[idx]
                retb = ret[idx]
                m = float(len(idx))

                # Forward pass
                h_pi, probs = self._forward_policy(xb)
                h_v, values = self._forward_value(xb)

                row_idx = np.arange(len(idx))
                pi_a = np.clip(probs[row_idx, ab], 1e-8, 1.0)
                new_lp = np.log(pi_a)
                ratio = np.exp(new_lp - old_lpb)
                clipped_ratio = np.clip(ratio, 1.0 - eps, 1.0 + eps)

                surr1 = ratio * advb
                surr2 = clipped_ratio * advb
                policy_loss = -float(np.mean(np.minimum(surr1, surr2)))

                entropy = -float(np.mean(np.sum(probs * np.log(probs + 1e-8), axis=1)))
                v_err = values - retb
                value_loss = 0.5 * float(np.mean(v_err * v_err))

                # Analytical gradients for actor logits
                use_unclipped = (surr1 <= surr2)
                d_loss_d_ratio = np.where(use_unclipped, -advb / m, 0.0)
                d_loss_d_logpi = d_loss_d_ratio * ratio

                one_hot = np.zeros_like(probs)
                one_hot[row_idx, ab] = 1.0
                d_policy_d_logits = d_loss_d_logpi[:, None] * (one_hot - probs)

                # Entropy bonus gradient: maximize H => minimize -entropy_coef * H
                log_p = np.log(probs + 1e-8)
                sum_p_log_p = np.sum(probs * log_p, axis=1, keepdims=True)
                d_ent_d_logits = (self.config.entropy_coef / m) * probs * (log_p - sum_p_log_p)
                d_logits = d_policy_d_logits + d_ent_d_logits

                g_pi_w2 = h_pi.T @ d_logits
                g_pi_b2 = np.sum(d_logits, axis=0)
                d_h_pi = (d_logits @ self.params["pi_w2"].T) * (1.0 - h_pi * h_pi)
                g_pi_w1 = xb.T @ d_h_pi
                g_pi_b1 = np.sum(d_h_pi, axis=0)

                # Analytical gradients for critic
                d_val = (self.config.value_coef * v_err / m)[:, None]
                g_v_w2 = h_v.T @ d_val
                g_v_b2 = np.sum(d_val, axis=0)
                d_h_v = (d_val @ self.params["v_w2"].T) * (1.0 - h_v * h_v)
                g_v_w1 = xb.T @ d_h_v
                g_v_b1 = np.sum(d_h_v, axis=0)

                grads = {
                    "pi_w1": g_pi_w1,
                    "pi_b1": g_pi_b1,
                    "pi_w2": g_pi_w2,
                    "pi_b2": g_pi_b2,
                    "v_w1": g_v_w1,
                    "v_b1": g_v_b1,
                    "v_w2": g_v_w2,
                    "v_b2": g_v_b2,
                }
                self._optimizer.step(self.params, grads, self.config.max_grad_norm)

                policy_losses.append(policy_loss)
                value_losses.append(value_loss)
                entropies.append(entropy)

        return {
            "policy_loss": float(np.mean(policy_losses)),
            "value_loss": float(np.mean(value_losses)),
            "entropy": float(np.mean(entropies)),
        }

    def save(self, directory: str | Path, prefix: str = "ppo_a1") -> Path:
        """Save policy weights and metadata to `directory`."""
        out_dir = Path(directory)
        out_dir.mkdir(parents=True, exist_ok=True)
        weights_path = out_dir / f"{prefix}.npz"
        meta_path = out_dir / f"{prefix}_meta.json"

        np.savez(weights_path, obs_scale=self.obs_scale, **self.params)
        meta = {
            "obs_dim": self.obs_dim,
            "action_dim": self.action_dim,
            "hidden_dim": self.config.hidden_dim,
            "learning_rate": self.config.learning_rate,
            "gamma": self.config.gamma,
            "gae_lambda": self.config.gae_lambda,
            "clip_epsilon": self.config.clip_epsilon,
            "seed": self.config.seed,
        }
        meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        return weights_path

    @classmethod
    def load(cls, weights_path: str | Path) -> "NumpyPPOAgent":
        """Load a previously saved `NumpyPPOAgent` checkpoint."""
        wp = Path(weights_path)
        meta_path = wp.with_name(wp.stem + "_meta.json")
        data = np.load(wp)
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        cfg = PPOConfig(
            hidden_dim=int(meta["hidden_dim"]),
            learning_rate=float(meta["learning_rate"]),
            gamma=float(meta["gamma"]),
            gae_lambda=float(meta["gae_lambda"]),
            clip_epsilon=float(meta["clip_epsilon"]),
            seed=int(meta["seed"]),
        )
        agent = cls(
            obs_dim=int(meta["obs_dim"]),
            action_dim=int(meta["action_dim"]),
            obs_scale=data["obs_scale"],
            config=cfg,
        )
        for key in agent.params:
            agent.params[key] = np.asarray(data[key], dtype=np.float64)
        return agent
