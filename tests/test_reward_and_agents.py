"""Tests for reward function, baseline agents, and NumpyPPOAgent."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np

from rl.agents import AdaptiveRuleAgent, FixedTimeAgent, NumpyPPOAgent, RandomAgent
from rl.config import PPOConfig, RewardConfig
from rl.metrics import A1Metrics, compute_reward


class TestRewardAndAgents(unittest.TestCase):
    def test_reward_signs_and_normalization(self) -> None:
        cfg = RewardConfig(alpha_waiting=0.45, beta_throughput=0.35, gamma_co2=0.20)
        low_congestion = A1Metrics(
            simulation_time_s=10.0,
            vehicle_count=5,
            average_speed_kmh=42.0,
            average_waiting_time_s=2.0,
            queue_length=1,
            throughput_veh=8,
            co2_emissions_g=20.0,
            current_phase=0,
            signal_state="GggrrrGGg",
            is_yellow=False,
        )
        high_congestion = A1Metrics(
            simulation_time_s=10.0,
            vehicle_count=30,
            average_speed_kmh=8.0,
            average_waiting_time_s=45.0,
            queue_length=25,
            throughput_veh=1,
            co2_emissions_g=140.0,
            current_phase=0,
            signal_state="GggrrrGGg",
            is_yellow=False,
        )
        r_good = compute_reward(low_congestion, cfg)
        r_bad = compute_reward(high_congestion, cfg)
        self.assertGreater(r_good.total_reward, r_bad.total_reward)
        self.assertLessEqual(r_good.waiting_term, 0.0)
        self.assertGreaterEqual(r_good.throughput_term, 0.0)
        self.assertLessEqual(r_good.co2_term, 0.0)

    def test_fixed_time_agent_switches_on_schedule(self) -> None:
        agent = FixedTimeAgent(green_duration_steps=3)
        dummy_obs = np.zeros(4, dtype=np.float32)
        actions = [agent.select_action(dummy_obs) for _ in range(7)]
        self.assertEqual(actions, [0, 0, 0, 1, 1, 1, 0])

    def test_adaptive_agent_switches_under_high_queue(self) -> None:
        agent = AdaptiveRuleAgent(min_green_steps=2, queue_switch_threshold=8.0)
        congested_obs = np.array([20.0, 10.0, 15.0, 12.0], dtype=np.float32)
        actions = [agent.select_action(congested_obs) for _ in range(4)]
        self.assertIn(1, actions)

    def test_random_agent_returns_valid_actions(self) -> None:
        agent = RandomAgent(seed=0)
        obs = np.zeros(4, dtype=np.float32)
        actions = {agent.select_action(obs) for _ in range(50)}
        self.assertTrue(actions.issubset({0, 1}))

    def test_numpy_ppo_update_and_save_load(self) -> None:
        cfg = PPOConfig(hidden_dim=16, update_epochs=2, batch_size=8, seed=7)
        agent = NumpyPPOAgent(obs_dim=4, action_dim=2, obs_scale=np.array([60, 60, 180, 60]), config=cfg)

        rng = np.random.default_rng(7)
        obs = rng.uniform(0, 30, size=(16, 4))
        actions = rng.integers(0, 2, size=(16,))
        old_lp = np.full(16, -0.693)
        rewards = rng.normal(0.0, 1.0, size=(16,))
        values = rng.normal(0.0, 0.5, size=(16,))
        dones = np.zeros(16)
        adv, ret = agent.compute_gae(rewards, values, dones, last_value=0.0)
        metrics = agent.update(obs, actions, old_lp, adv, ret)
        self.assertIn("policy_loss", metrics)
        self.assertTrue(np.isfinite(metrics["policy_loss"]))

        with tempfile.TemporaryDirectory() as tmpdir:
            weights_path = agent.save(tmpdir, prefix="test_ppo")
            loaded = NumpyPPOAgent.load(weights_path)
            probe = np.array([10.0, 25.0, 5.0, 6.0], dtype=np.float32)
            self.assertEqual(agent.select_action(probe), loaded.select_action(probe))


if __name__ == "__main__":
    unittest.main()
