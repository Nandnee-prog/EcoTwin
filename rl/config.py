"""Configuration dataclasses for EcoTwin RL environment, safety, rewards, and PPO.

Junction phase definitions and lane metadata are grounded directly in Member 1's
SUMO signalized network:
    traffic_simulation/network/eco_twin_signals_v2.net.xml (on origin/member-1-sumo)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Tuple


@dataclass(frozen=True)
class SignalPhaseSpec:
    """Metadata for a single SUMO traffic-light phase."""

    index: int
    state: str
    default_duration: float
    is_green: bool
    is_yellow: bool
    min_duration: float = 0.0
    max_duration: float = 0.0


@dataclass(frozen=True)
class JunctionConfig:
    """Configuration describing a signalized junction and its safety constraints."""

    junction_id: str
    incoming_lanes: Tuple[str, ...]
    phases: Tuple[SignalPhaseSpec, ...]
    green_phase_indices: Tuple[int, int]
    yellow_transition_map: Dict[Tuple[int, int], int]
    min_green_seconds: float = 5.0
    max_green_seconds: float = 50.0
    yellow_seconds: float = 3.0
    max_speed_mps: float = 13.89  # 50 km/h from eco_twin_signals_v2.net.xml
    lane_length_meters: float = 289.6
    known_safety_flags: Tuple[str, ...] = ()

    @property
    def controlled_lane_count(self) -> int:
        """Number of unique incoming lanes used for deduplicated observations."""
        return len(set(self.incoming_lanes))


@dataclass(frozen=True)
class RewardConfig:
    """Weights and normalization scales for R = -alpha*W + beta*T - gamma*C.

    All raw quantities are normalized to roughly [0, 1] per decision step so no
    single unit (seconds vs. vehicles vs. grams of CO2) dominates the gradient.

    Units before normalization (per RL decision interval `delta_time` seconds):
      - waiting_time_s: mean waiting time of vehicles on A1 incoming lanes (s)
      - throughput_veh: vehicles departing A1 incoming lanes during step (veh)
      - co2_g: simulated CO2 emitted on A1 incoming lanes during step (g)
    """

    alpha_waiting: float = 0.45
    beta_throughput: float = 0.35
    gamma_co2: float = 0.20

    # Normalization reference scales grounded in A1 single-lane geometry and
    # Member 1's HIGH traffic scenario (~300 veh over 300s across the 3x3 grid).
    waiting_scale_s: float = 60.0
    throughput_scale_veh: float = 10.0
    co2_scale_g: float = 150.0


@dataclass(frozen=True)
class EnvConfig:
    """Environment stepping, observation bounds, and episode settings."""

    junction_id: str = "A1"
    decision_interval_s: int = 5
    episode_duration_s: int = 300
    max_vehicles_obs: float = 60.0
    max_speed_kmh_obs: float = 60.0
    max_waiting_time_s_obs: float = 180.0
    max_queue_length_obs: float = 60.0
    # Safety mode: when False, the environment refuses to bypass an unresolved
    # safety flag on real SUMO backends unless explicitly acknowledged.
    allow_unverified_safety_on_sumo: bool = False
    seed: int = 42
    reward: RewardConfig = field(default_factory=RewardConfig)


@dataclass(frozen=True)
class PPOConfig:
    """Hyperparameters for the standalone NumPy PPO agent."""

    learning_rate: float = 3e-4
    gamma: float = 0.99
    gae_lambda: float = 0.95
    clip_epsilon: float = 0.2
    entropy_coef: float = 0.01
    value_coef: float = 0.5
    max_grad_norm: float = 0.5
    hidden_dim: int = 32
    update_epochs: int = 4
    batch_size: int = 64
    rollout_steps: int = 240
    total_timesteps: int = 7200
    seed: int = 42


def _build_default_junctions() -> Dict[str, JunctionConfig]:
    """Build verified junction configs extracted from eco_twin_signals_v2.net.xml."""
    a1 = JunctionConfig(
        junction_id="A1",
        incoming_lanes=("A2A1_0", "B1A1_0", "A0A1_0"),
        phases=(
            SignalPhaseSpec(0, "GggrrrGGg", 42.0, is_green=True, is_yellow=False, min_duration=5.0, max_duration=50.0),
            SignalPhaseSpec(1, "yyyrrrGyy", 3.0, is_green=False, is_yellow=True),
            SignalPhaseSpec(2, "rrrGGgGrr", 42.0, is_green=True, is_yellow=False, min_duration=5.0, max_duration=50.0),
            SignalPhaseSpec(3, "rrryyyGrr", 3.0, is_green=False, is_yellow=True),
        ),
        green_phase_indices=(0, 2),
        yellow_transition_map={(0, 2): 1, (2, 0): 3},
        min_green_seconds=5.0,
        max_green_seconds=50.0,
        yellow_seconds=3.0,
        known_safety_flags=(
            "A1 linkIndex=6 (A0A1 -> A1B1 right turn) remains 'G' across ALL 4 phases, "
            "including yellow transition phases 1 and 3. Requires Member 1 verification "
            "of conflict-free protected right-turn geometry before live SUMO deployment.",
        ),
    )

    b0 = JunctionConfig(
        junction_id="B0",
        incoming_lanes=("B1B0_0", "C0B0_0", "A0B0_0"),
        phases=(
            SignalPhaseSpec(0, "rrrGGgGgg", 42.0, is_green=True, is_yellow=False, min_duration=5.0, max_duration=50.0),
            SignalPhaseSpec(1, "rrrGyyyyy", 3.0, is_green=False, is_yellow=True),
            SignalPhaseSpec(2, "GGgGrrrrr", 42.0, is_green=True, is_yellow=False, min_duration=5.0, max_duration=50.0),
            SignalPhaseSpec(3, "yyyGrrrrr", 3.0, is_green=False, is_yellow=True),
        ),
        green_phase_indices=(0, 2),
        yellow_transition_map={(0, 2): 1, (2, 0): 3},
        min_green_seconds=5.0,
        max_green_seconds=50.0,
        yellow_seconds=3.0,
        known_safety_flags=(
            "B0 linkIndex=3 remains 'G' across ALL 4 phases. Verify with Member 1 before live SUMO deployment.",
        ),
    )

    b1 = JunctionConfig(
        junction_id="B1",
        incoming_lanes=("B2B1_0", "C1B1_0", "B0B1_0", "A1B1_0"),
        phases=(
            SignalPhaseSpec(0, "GGggrrrrGGggrrrr", 42.0, is_green=True, is_yellow=False, min_duration=5.0, max_duration=50.0),
            SignalPhaseSpec(1, "yyyyrrrryyyyrrrr", 3.0, is_green=False, is_yellow=True),
            SignalPhaseSpec(2, "rrrrGGggrrrrGGgg", 42.0, is_green=True, is_yellow=False, min_duration=5.0, max_duration=50.0),
            SignalPhaseSpec(3, "rrrryyyyrrrryyyy", 3.0, is_green=False, is_yellow=True),
        ),
        green_phase_indices=(0, 2),
        yellow_transition_map={(0, 2): 1, (2, 0): 3},
        min_green_seconds=5.0,
        max_green_seconds=50.0,
        yellow_seconds=3.0,
        known_safety_flags=(),
    )

    c1 = JunctionConfig(
        junction_id="C1",
        incoming_lanes=("C2C1_0", "C0C1_0", "B1C1_0"),
        phases=(
            SignalPhaseSpec(0, "GGgGggrrr", 42.0, is_green=True, is_yellow=False, min_duration=5.0, max_duration=50.0),
            SignalPhaseSpec(1, "Gyyyyyrrr", 3.0, is_green=False, is_yellow=True),
            SignalPhaseSpec(2, "GrrrrrGGg", 42.0, is_green=True, is_yellow=False, min_duration=5.0, max_duration=50.0),
            SignalPhaseSpec(3, "Grrrrryyy", 3.0, is_green=False, is_yellow=True),
        ),
        green_phase_indices=(0, 2),
        yellow_transition_map={(0, 2): 1, (2, 0): 3},
        min_green_seconds=5.0,
        max_green_seconds=50.0,
        yellow_seconds=3.0,
        known_safety_flags=(
            "C1 linkIndex=0 remains 'G' across ALL 4 phases. Verify with Member 1 before live SUMO deployment.",
        ),
    )

    return {"A1": a1, "B0": b0, "B1": b1, "C1": c1}


DEFAULT_JUNCTION_CONFIGS: Dict[str, JunctionConfig] = _build_default_junctions()
