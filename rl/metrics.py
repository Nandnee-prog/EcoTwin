"""Traffic metrics, reward calculation, and backend/frontend telemetry schema."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict

from rl.config import RewardConfig


@dataclass(frozen=True)
class A1Metrics:
    """Junction-specific metrics collected over one RL decision step."""

    simulation_time_s: float
    vehicle_count: int
    average_speed_kmh: float
    average_waiting_time_s: float
    queue_length: int
    throughput_veh: int
    co2_emissions_g: float
    current_phase: int
    signal_state: str
    is_yellow: bool


@dataclass(frozen=True)
class RewardBreakdown:
    """Transparent decomposition of R = -alpha*W + beta*T - gamma*C."""

    waiting_normalized: float
    throughput_normalized: float
    co2_normalized: float
    waiting_term: float
    throughput_term: float
    co2_term: float
    total_reward: float


@dataclass(frozen=True)
class DashboardTelemetrySnapshot:
    """Proposed JSON-serializable telemetry schema for Backend/Frontend (Member 4).

    NOTE: Provisional schema coordinated for API/WebSocket integration.
    CO2 values represent simulated vehicle emission estimates (grams per step),
    NOT atmospheric CO2 concentration or dispersion measurements.
    """

    junction_id: str
    simulation_time_s: float
    vehicle_count: int
    average_speed_kmh: float
    waiting_time_s: float
    queue_length: int
    throughput_veh: int
    co2_emissions_g: float
    current_phase: int
    signal_state: str
    selected_action: int
    reward: float
    data_source: str  # "mock" or "sumo"

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


def compute_reward(
    metrics: A1Metrics,
    config: RewardConfig,
) -> RewardBreakdown:
    """Compute normalized reward: R = -alpha*W_norm + beta*T_norm - gamma*C_norm.

    Each term is normalized by its reference scale and clipped to [0, 5] so that
    extreme outlier spikes cannot destabilize policy gradients.
    """
    w_norm = min(max(metrics.average_waiting_time_s / max(config.waiting_scale_s, 1e-6), 0.0), 5.0)
    t_norm = min(max(metrics.throughput_veh / max(config.throughput_scale_veh, 1e-6), 0.0), 5.0)
    c_norm = min(max(metrics.co2_emissions_g / max(config.co2_scale_g, 1e-6), 0.0), 5.0)

    waiting_term = -config.alpha_waiting * w_norm
    throughput_term = config.beta_throughput * t_norm
    co2_term = -config.gamma_co2 * c_norm
    total = waiting_term + throughput_term + co2_term

    return RewardBreakdown(
        waiting_normalized=w_norm,
        throughput_normalized=t_norm,
        co2_normalized=c_norm,
        waiting_term=waiting_term,
        throughput_term=throughput_term,
        co2_term=co2_term,
        total_reward=float(total),
    )
