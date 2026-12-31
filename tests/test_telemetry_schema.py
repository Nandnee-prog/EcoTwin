"""Tests for Backend/Frontend telemetry JSON schema."""

from __future__ import annotations

import json
import unittest

from rl.config import EnvConfig
from rl.env import EcoTwinSignalEnv

REQUIRED_KEYS = {
    "junction_id",
    "simulation_time_s",
    "vehicle_count",
    "average_speed_kmh",
    "waiting_time_s",
    "queue_length",
    "throughput_veh",
    "co2_emissions_g",
    "current_phase",
    "signal_state",
    "selected_action",
    "reward",
    "data_source",
}


class TestTelemetrySchema(unittest.TestCase):
    def test_step_telemetry_is_complete_and_json_serializable(self) -> None:
        env = EcoTwinSignalEnv(config=EnvConfig(junction_id="A1", episode_duration_s=20))
        env.reset(seed=42)
        _, _, _, _, info = env.step(1)
        tel = info["telemetry"]

        self.assertEqual(set(tel.keys()), REQUIRED_KEYS)
        encoded = json.dumps(tel)
        decoded = json.loads(encoded)
        self.assertEqual(decoded["junction_id"], "A1")
        self.assertEqual(decoded["data_source"], "mock")
        env.close()


if __name__ == "__main__":
    unittest.main()
