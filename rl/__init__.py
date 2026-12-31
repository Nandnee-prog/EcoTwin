"""EcoTwin Reinforcement Learning module (Member 2).

Provides a modular, Gymnasium-compatible traffic signal control environment
starting with junction A1 and structured to expand cleanly to B0, B1, and C1.
"""

from rl.config import (
    DEFAULT_JUNCTION_CONFIGS,
    EnvConfig,
    JunctionConfig,
    PPOConfig,
    RewardConfig,
    SignalPhaseSpec,
)
from rl.env import EcoTwinSignalEnv
from rl.metrics import (
    A1Metrics,
    DashboardTelemetrySnapshot,
    RewardBreakdown,
    compute_reward,
)
from rl.signal_safety import (
    SafeSignalTransitionManager,
    SignalSafetyReport,
    audit_junction_safety,
)
from rl.traffic_backend import (
    BaseTrafficBackend,
    MockTrafficBackend,
    SumoTraCIBackend,
)

__all__ = [
    "A1Metrics",
    "BaseTrafficBackend",
    "DEFAULT_JUNCTION_CONFIGS",
    "DashboardTelemetrySnapshot",
    "EcoTwinSignalEnv",
    "EnvConfig",
    "JunctionConfig",
    "MockTrafficBackend",
    "PPOConfig",
    "RewardBreakdown",
    "RewardConfig",
    "SafeSignalTransitionManager",
    "SignalPhaseSpec",
    "SignalSafetyReport",
    "SumoTraCIBackend",
    "audit_junction_safety",
    "compute_reward",
]
