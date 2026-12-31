"""Signal transition safety manager and static tlLogic safety auditor.

Enforces three core safety invariants for EcoTwin RL traffic signal control:
  1. The RL agent can ONLY request green phases (action 0 -> green_phase_indices[0],
     action 1 -> green_phase_indices[1]). It can NEVER directly select a yellow phase.
  2. Every switch from one green phase to the other automatically inserts the
     configured yellow clearance phase for `yellow_seconds`.
  3. Switching is blocked until `min_green_seconds` has elapsed in the current
     green phase, preventing unsafe rapid oscillation ("flickering").

It also inspects the junction's SUMO phase strings to detect links that remain
permanently green ('G' or 'g') across every phase — such as A1's linkIndex=6.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

from rl.config import JunctionConfig


@dataclass(frozen=True)
class SignalSafetyReport:
    """Result of auditing a junction's SUMO tlLogic definition."""

    junction_id: str
    always_green_link_indices: Tuple[int, ...]
    yellow_missing_clearance_indices: Tuple[int, ...]
    warnings: Tuple[str, ...]

    @property
    def is_fully_verified(self) -> bool:
        """True only when no always-green or missing-clearance anomalies exist."""
        return len(self.always_green_link_indices) == 0 and len(self.warnings) == 0


def audit_junction_safety(config: JunctionConfig) -> SignalSafetyReport:
    """Inspect a JunctionConfig's phase strings for persistent green links."""
    if not config.phases:
        return SignalSafetyReport(
            junction_id=config.junction_id,
            always_green_link_indices=(),
            yellow_missing_clearance_indices=(),
            warnings=("Junction has no configured phases.",),
        )

    link_count = len(config.phases[0].state)
    always_green: List[int] = []
    yellow_missing_clearance: List[int] = []
    warnings: List[str] = []

    for phase in config.phases:
        if len(phase.state) != link_count:
            warnings.append(
                f"Phase {phase.index} state length ({len(phase.state)}) "
                f"does not match phase 0 length ({link_count})."
            )

    for idx in range(link_count):
        chars = [phase.state[idx] for phase in config.phases if idx < len(phase.state)]
        if all(c in ("G", "g") for c in chars):
            always_green.append(idx)
            warnings.append(
                f"{config.junction_id} linkIndex={idx} stays green ('G'/'g') "
                "across ALL phases, including yellow transitions."
            )
        elif any(
            phase.is_yellow and idx < len(phase.state) and phase.state[idx] in ("G", "g")
            for phase in config.phases
        ):
            yellow_missing_clearance.append(idx)
            warnings.append(
                f"{config.junction_id} linkIndex={idx} remains green during a yellow phase."
            )

    # Also verify that every pair of distinct green phases has a yellow transition
    g0, g1 = config.green_phase_indices
    for src, dst in ((g0, g1), (g1, g0)):
        if (src, dst) not in config.yellow_transition_map:
            warnings.append(
                f"{config.junction_id} missing yellow transition from phase {src} to {dst}."
            )

    return SignalSafetyReport(
        junction_id=config.junction_id,
        always_green_link_indices=tuple(always_green),
        yellow_missing_clearance_indices=tuple(yellow_missing_clearance),
        warnings=tuple(warnings),
    )


class SafeSignalTransitionManager:
    """State machine managing safe green -> yellow -> green transitions."""

    def __init__(self, config: JunctionConfig) -> None:
        self.config = config
        self.safety_report = audit_junction_safety(config)
        self.current_phase: int = config.green_phase_indices[0]
        self.pending_green_phase: int | None = None
        self.time_in_phase: float = 0.0
        self.last_requested_action: int = 0
        self.switches_completed: int = 0
        self.switches_blocked_min_green: int = 0

    def reset(self, initial_action: int = 0) -> int:
        """Reset signal state machine to the initial green phase."""
        target_green = self._action_to_green_phase(initial_action)
        self.current_phase = target_green
        self.pending_green_phase = None
        self.time_in_phase = 0.0
        self.last_requested_action = initial_action
        self.switches_completed = 0
        self.switches_blocked_min_green = 0
        return self.current_phase

    def _action_to_green_phase(self, action: int) -> int:
        if not isinstance(action, int) or isinstance(action, bool):
            raise ValueError(f"Action must be an integer (0 or 1), got {type(action).__name__}.")
        if action not in (0, 1):
            raise ValueError(f"Invalid action {action}. Expected 0 or 1 (green phases only).")
        return self.config.green_phase_indices[action]

    @property
    def is_in_yellow(self) -> bool:
        return self.config.phases[self.current_phase].is_yellow

    @property
    def current_state_string(self) -> str:
        return self.config.phases[self.current_phase].state

    def request_action(self, action: int) -> Tuple[int, bool]:
        """Register an RL agent action (0 or 1) and return (phase_to_apply, transition_started).

        Does NOT allow directly jumping to a yellow phase or skipping yellow
        clearance between two green phases.
        """
        target_green = self._action_to_green_phase(int(action))
        self.last_requested_action = int(action)

        # Already transitioning through yellow: keep finishing clearance
        if self.is_in_yellow:
            self.pending_green_phase = target_green
            return self.current_phase, False

        # Already on requested green phase
        if self.current_phase == target_green:
            return self.current_phase, False

        # Enforce minimum green time before allowing a switch
        if self.time_in_phase < self.config.min_green_seconds:
            self.switches_blocked_min_green += 1
            return self.current_phase, False

        # Begin safe yellow clearance phase
        yellow_phase = self.config.yellow_transition_map[(self.current_phase, target_green)]
        self.current_phase = yellow_phase
        self.pending_green_phase = target_green
        self.time_in_phase = 0.0
        return self.current_phase, True

    def advance_time(self, dt_seconds: float) -> int:
        """Advance elapsed time by `dt_seconds` and complete yellow clearance when due."""
        if dt_seconds < 0:
            raise ValueError("dt_seconds must be non-negative.")

        self.time_in_phase += dt_seconds

        if self.is_in_yellow and self.time_in_phase >= self.config.yellow_seconds:
            if self.pending_green_phase is not None:
                self.current_phase = self.pending_green_phase
                self.pending_green_phase = None
            else:
                # Defensive fallback to first green phase
                self.current_phase = self.config.green_phase_indices[0]
            self.time_in_phase = 0.0
            self.switches_completed += 1

        return self.current_phase

    def get_status(self) -> Dict[str, object]:
        """Return a serializable snapshot of signal state and safety metrics."""
        return {
            "junction_id": self.config.junction_id,
            "current_phase": self.current_phase,
            "signal_state": self.current_state_string,
            "is_yellow": self.is_in_yellow,
            "time_in_phase_s": round(self.time_in_phase, 2),
            "pending_green_phase": self.pending_green_phase,
            "last_requested_action": self.last_requested_action,
            "switches_completed": self.switches_completed,
            "switches_blocked_min_green": self.switches_blocked_min_green,
            "safety_verified": self.safety_report.is_fully_verified,
            "always_green_link_indices": list(self.safety_report.always_green_link_indices),
        }
