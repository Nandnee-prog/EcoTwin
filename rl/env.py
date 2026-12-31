"""Gymnasium-compatible EcoTwin traffic signal control environment.

Default target junction: A1 (extensible to B0, B1, C1 via EnvConfig.junction_id).

Observation space (4 float32 features, junction-specific & deduplicated):
    [0] vehicle_count        (veh)   range [0, max_vehicles_obs]
    [1] average_speed_kmh    (km/h)  range [0, max_speed_kmh_obs]
    [2] average_waiting_time (s)     range [0, max_waiting_time_s_obs]
    [3] queue_length         (veh)   range [0, max_queue_length_obs]

Action space (Discrete(2)):
    0 -> Request first green phase  (A1 phase 0: GggrrrGGg)
    1 -> Request second green phase (A1 phase 2: rrrGGgGrr)
    Yellow clearance transitions are managed automatically by SafeSignalTransitionManager.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

import gymnasium as gym
from gymnasium import spaces
import numpy as np

from rl.config import DEFAULT_JUNCTION_CONFIGS, EnvConfig, JunctionConfig
from rl.metrics import A1Metrics, DashboardTelemetrySnapshot, compute_reward
from rl.traffic_backend import BaseTrafficBackend, MockTrafficBackend


class EcoTwinSignalEnv(gym.Env):
    """Single-junction Gymnasium environment for EcoTwin RL traffic control."""

    metadata = {"render_modes": ["ansi"], "render_fps": 1}

    def __init__(
        self,
        config: Optional[EnvConfig] = None,
        backend: Optional[BaseTrafficBackend] = None,
        scenario: str = "high",
        render_mode: Optional[str] = None,
    ) -> None:
        super().__init__()
        self.config = config or EnvConfig()
        self.render_mode = render_mode
        self.scenario = scenario

        if self.config.junction_id not in DEFAULT_JUNCTION_CONFIGS:
            raise ValueError(
                f"Unknown junction '{self.config.junction_id}'. "
                f"Supported: {sorted(DEFAULT_JUNCTION_CONFIGS)}."
            )
        self.junction_config: JunctionConfig = DEFAULT_JUNCTION_CONFIGS[self.config.junction_id]

        if backend is not None:
            self.backend = backend
        else:
            self.backend = MockTrafficBackend(
                junction_config=self.junction_config,
                scenario=scenario,
                episode_duration_s=self.config.episode_duration_s,
            )

        self.action_space = spaces.Discrete(2)
        self.observation_space = spaces.Box(
            low=np.array([0.0, 0.0, 0.0, 0.0], dtype=np.float32),
            high=np.array(
                [
                    self.config.max_vehicles_obs,
                    self.config.max_speed_kmh_obs,
                    self.config.max_waiting_time_s_obs,
                    self.config.max_queue_length_obs,
                ],
                dtype=np.float32,
            ),
            dtype=np.float32,
        )

        self._last_metrics: Optional[A1Metrics] = None
        self._step_count: int = 0
        self._episode_reward: float = 0.0
        self._last_action: int = 0
        self._episode_history: list[DashboardTelemetrySnapshot] = []

    def _metrics_to_obs(self, metrics: A1Metrics) -> np.ndarray:
        raw = np.array(
            [
                float(metrics.vehicle_count),
                float(metrics.average_speed_kmh),
                float(metrics.average_waiting_time_s),
                float(metrics.queue_length),
            ],
            dtype=np.float32,
        )
        return np.clip(raw, self.observation_space.low, self.observation_space.high)

    def _build_telemetry(
        self,
        metrics: A1Metrics,
        action: int,
        reward: float,
    ) -> DashboardTelemetrySnapshot:
        return DashboardTelemetrySnapshot(
            junction_id=self.junction_config.junction_id,
            simulation_time_s=metrics.simulation_time_s,
            vehicle_count=metrics.vehicle_count,
            average_speed_kmh=metrics.average_speed_kmh,
            waiting_time_s=metrics.average_waiting_time_s,
            queue_length=metrics.queue_length,
            throughput_veh=metrics.throughput_veh,
            co2_emissions_g=metrics.co2_emissions_g,
            current_phase=metrics.current_phase,
            signal_state=metrics.signal_state,
            selected_action=int(action),
            reward=round(float(reward), 5),
            data_source=self.backend.data_source,
        )

    def reset(
        self,
        *,
        seed: Optional[int] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        super().reset(seed=seed)
        effective_seed = self.config.seed if seed is None else int(seed)
        metrics = self.backend.reset(seed=effective_seed)
        self._last_metrics = metrics
        self._step_count = 0
        self._episode_reward = 0.0
        self._last_action = 0
        self._episode_history = []

        obs = self._metrics_to_obs(metrics)
        telemetry = self._build_telemetry(metrics, action=0, reward=0.0)
        info: Dict[str, Any] = {
            "telemetry": telemetry.to_dict(),
            "signal_status": self.backend.safety_manager.get_status(),
            "data_source": self.backend.data_source,
        }
        return obs, info

    def step(
        self, action: int
    ) -> Tuple[np.ndarray, float, bool, bool, Dict[str, Any]]:
        # Handle numpy scalar integers cleanly
        if isinstance(action, np.integer):
            action = int(action)
        if not self.action_space.contains(action):
            raise ValueError(
                f"Invalid action {action!r}. Action must be 0 or 1 (green phases only)."
            )

        metrics, sim_ended = self.backend.step(
            action=int(action),
            decision_interval_s=self.config.decision_interval_s,
        )
        breakdown = compute_reward(metrics, self.config.reward)

        self._step_count += 1
        self._last_action = int(action)
        self._last_metrics = metrics
        self._episode_reward += breakdown.total_reward

        terminated = bool(sim_ended)
        truncated = bool(
            not terminated and metrics.simulation_time_s >= self.config.episode_duration_s
        )

        obs = self._metrics_to_obs(metrics)
        telemetry = self._build_telemetry(metrics, action=action, reward=breakdown.total_reward)
        self._episode_history.append(telemetry)

        info: Dict[str, Any] = {
            "reward_breakdown": {
                "waiting_term": round(breakdown.waiting_term, 5),
                "throughput_term": round(breakdown.throughput_term, 5),
                "co2_term": round(breakdown.co2_term, 5),
                "total_reward": round(breakdown.total_reward, 5),
            },
            "telemetry": telemetry.to_dict(),
            "signal_status": self.backend.safety_manager.get_status(),
            "data_source": self.backend.data_source,
            "step_count": self._step_count,
            "episode_reward": round(self._episode_reward, 5),
        }
        return obs, float(breakdown.total_reward), terminated, truncated, info

    def render(self) -> Optional[str]:
        if self._last_metrics is None:
            return None
        m = self._last_metrics
        line = (
            f"[{self.junction_config.junction_id} | {self.backend.data_source}] "
            f"t={m.simulation_time_s:5.0f}s | phase={m.current_phase} ({m.signal_state}) | "
            f"veh={m.vehicle_count:2d} | spd={m.average_speed_kmh:5.1f} km/h | "
            f"wait={m.average_waiting_time_s:5.1f}s | q={m.queue_length:2d} | "
            f"CO2={m.co2_emissions_g:6.1f}g"
        )
        if self.render_mode == "ansi":
            return line
        print(line)
        return line

    def get_episode_history(self) -> list[Dict[str, object]]:
        """Return list of dashboard-ready telemetry dicts from the current episode."""
        return [snap.to_dict() for snap in self._episode_history]

    def close(self) -> None:
        self.backend.close()
