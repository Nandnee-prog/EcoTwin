"""Tests for EcoTwinSignalEnv Gymnasium compatibility (uses MockTrafficBackend)."""

from __future__ import annotations

import unittest

import numpy as np
from gymnasium.utils.env_checker import check_env

from rl.config import EnvConfig
from rl.env import EcoTwinSignalEnv


class TestEcoTwinSignalEnv(unittest.TestCase):
    def test_gymnasium_check_env_passes(self) -> None:
        env = EcoTwinSignalEnv(config=EnvConfig(junction_id="A1", episode_duration_s=60))
        try:
            check_env(env, skip_render_check=True)
        finally:
            env.close()

    def test_reset_and_step_contract(self) -> None:
        env = EcoTwinSignalEnv(config=EnvConfig(junction_id="A1", episode_duration_s=30))
        try:
            obs, info = env.reset(seed=123)
            self.assertEqual(obs.shape, (4,))
            self.assertEqual(obs.dtype, np.float32)
            self.assertTrue(env.observation_space.contains(obs))
            self.assertIn("telemetry", info)
            self.assertEqual(info["data_source"], "mock")

            obs2, reward, terminated, truncated, step_info = env.step(0)
            self.assertTrue(env.observation_space.contains(obs2))
            self.assertIsInstance(reward, float)
            self.assertIsInstance(terminated, bool)
            self.assertIsInstance(truncated, bool)
            self.assertIn("reward_breakdown", step_info)
            self.assertIn("signal_status", step_info)
        finally:
            env.close()

    def test_invalid_actions_rejected(self) -> None:
        env = EcoTwinSignalEnv()
        env.reset(seed=1)
        for bad_action in (-1, 2, 3, "green"):
            with self.assertRaises(ValueError):
                env.step(bad_action)  # type: ignore[arg-type]
        env.close()

    def test_episode_ends_at_configured_duration(self) -> None:
        env = EcoTwinSignalEnv(
            config=EnvConfig(junction_id="A1", decision_interval_s=5, episode_duration_s=20)
        )
        env.reset(seed=7)
        done = False
        steps = 0
        while not done:
            _, _, terminated, truncated, _ = env.step(0)
            done = terminated or truncated
            steps += 1
        self.assertEqual(steps, 4)
        env.close()

    def test_multi_junction_instantiation(self) -> None:
        for jid in ("A1", "B0", "B1", "C1"):
            env = EcoTwinSignalEnv(config=EnvConfig(junction_id=jid, episode_duration_s=20))
            obs, _ = env.reset(seed=5)
            self.assertTrue(env.observation_space.contains(obs))
            env.close()


if __name__ == "__main__":
    unittest.main()
