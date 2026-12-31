"""Traffic simulation backends for EcoTwin RL environment.

Provides two interchangeable implementations behind `BaseTrafficBackend`:
  1. `MockTrafficBackend`: Self-contained, deterministic simulation of a single
     signalized junction (default A1) for offline testing, RL training, and
     debugging when SUMO is unavailable. Clearly tagged `data_source="mock"`.
  2. `SumoTraCIBackend`: Real SUMO/TraCI backend reusing Member 1's network and
     signal safety constraints. Tagged `data_source="sumo"`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

import numpy as np

from rl.config import JunctionConfig
from rl.metrics import A1Metrics
from rl.signal_safety import SafeSignalTransitionManager


class BaseTrafficBackend(ABC):
    """Abstract interface separating Gymnasium logic from simulation transport."""

    data_source: str = "abstract"

    def __init__(self, junction_config: JunctionConfig) -> None:
        self.junction_config = junction_config
        self.safety_manager = SafeSignalTransitionManager(junction_config)

    @abstractmethod
    def reset(self, seed: int) -> A1Metrics:
        """Start/reset simulation and return initial junction-specific metrics."""

    @abstractmethod
    def step(self, action: int, decision_interval_s: int) -> Tuple[A1Metrics, bool]:
        """Apply RL action (0 or 1), advance `decision_interval_s` seconds.

        Returns:
            (metrics, simulation_ended)
        """

    @abstractmethod
    def close(self) -> None:
        """Cleanly release simulation resources."""


class MockTrafficBackend(BaseTrafficBackend):
    """Deterministic single-junction traffic simulator for offline RL development.

    Models junction A1's 3 unique incoming lanes:
      - Phase 0 (action 0, NS green): serves A2A1_0 and A0A1_0
      - Phase 2 (action 1, EW green): serves B1A1_0 (and protected right turn)
    Also models yellow clearance loss (zero discharge during yellow), queue
    spillback, average speed degradation with congestion, cumulative waiting
    time on stopped vehicles, and simulated CO2 emissions (idle vs. moving).

    IMPORTANT: This is a surrogate simulator for RL pipeline verification and
    offline development only. It does NOT replace real SUMO validation.
    """

    data_source: str = "mock"

    _SCENARIO_ARRIVAL_RATES: Dict[str, Tuple[float, ...]] = {
        # Per-second Poisson arrival means for each incoming lane
        "low": (0.04, 0.03, 0.03),
        "medium": (0.11, 0.14, 0.07),
        "high": (0.20, 0.28, 0.14),
    }

    def __init__(
        self,
        junction_config: JunctionConfig,
        scenario: str = "high",
        episode_duration_s: int = 300,
    ) -> None:
        super().__init__(junction_config)
        if scenario not in self._SCENARIO_ARRIVAL_RATES:
            raise ValueError(
                f"Unknown scenario '{scenario}'. Choose from {list(self._SCENARIO_ARRIVAL_RATES)}."
            )
        self.scenario = scenario
        self.episode_duration_s = episode_duration_s
        self._rng = np.random.default_rng(42)
        self._sim_time_s = 0.0
        self._lane_queues: np.ndarray = np.zeros(junction_config.controlled_lane_count, dtype=np.float64)
        self._lane_waiting_s: np.ndarray = np.zeros(junction_config.controlled_lane_count, dtype=np.float64)
        self._max_lane_capacity = 40.0

    def _lane_arrival_rates(self) -> np.ndarray:
        base = self._SCENARIO_ARRIVAL_RATES[self.scenario]
        n_lanes = self.junction_config.controlled_lane_count
        rates = [base[i % len(base)] for i in range(n_lanes)]
        return np.asarray(rates, dtype=np.float64)

    def _phase_discharge_mask(self, phase_index: int) -> np.ndarray:
        """Return per-lane discharge capacity (veh/s) for the active phase."""
        n_lanes = self.junction_config.controlled_lane_count
        phase = self.junction_config.phases[phase_index]
        if phase.is_yellow:
            return np.zeros(n_lanes, dtype=np.float64)

        mask = np.zeros(n_lanes, dtype=np.float64)
        if phase_index == self.junction_config.green_phase_indices[0]:
            # Action 0 (NS green): serves lane 0 (A2A1_0) and lane 2 (A0A1_0), etc.
            for idx in range(n_lanes):
                if idx != 1:
                    mask[idx] = 0.55
        else:
            # Action 1 (EW green): serves lane 1 (B1A1_0) strongly
            if n_lanes > 1:
                mask[1] = 0.65
            # Partial right-turn clearance on lane 2 (mirrors linkIndex=6 behavior)
            if n_lanes > 2:
                mask[2] = 0.15
        return mask

    def reset(self, seed: int) -> A1Metrics:
        self._rng = np.random.default_rng(seed)
        self._sim_time_s = 0.0
        self.safety_manager.reset(initial_action=0)
        n_lanes = self.junction_config.controlled_lane_count
        # Start with light-to-moderate initial queues so step 0 is informative
        self._lane_queues = self._rng.integers(2, 7, size=n_lanes).astype(np.float64)
        self._lane_waiting_s = self._lane_queues * 2.0
        return self._build_metrics(throughput_veh=0, co2_g=self._estimate_co2_g(0, 0.0))

    def _estimate_co2_g(self, discharged: int, avg_speed_kmh: float) -> float:
        """Simplified vehicle CO2 emission estimate (g) per 1-second tick.

        Idle/queued vehicles emit ~0.8 g/s; moving vehicles emit ~1.6 g/s.
        These are synthetic surrogate values for RL pipeline testing only.
        """
        queued_vehicles = float(np.sum(self._lane_queues))
        idle_co2 = queued_vehicles * 0.85
        moving_co2 = float(discharged) * (1.8 if avg_speed_kmh < 25.0 else 1.2)
        return idle_co2 + moving_co2

    def _build_metrics(self, throughput_veh: int, co2_g: float) -> A1Metrics:
        total_vehicles = int(round(float(np.sum(self._lane_queues))))
        queue_length = int(round(float(np.sum(np.maximum(self._lane_queues - 0.5, 0.0)))))
        max_kmh = self.junction_config.max_speed_mps * 3.6
        if total_vehicles > 0:
            congestion_ratio = min(total_vehicles / (self._max_lane_capacity * 0.6), 1.0)
            avg_speed_kmh = max(2.0, max_kmh * (1.0 - 0.88 * congestion_ratio))
            avg_waiting_s = float(np.sum(self._lane_waiting_s) / max(total_vehicles, 1))
        else:
            avg_speed_kmh = max_kmh
            avg_waiting_s = 0.0

        return A1Metrics(
            simulation_time_s=self._sim_time_s,
            vehicle_count=total_vehicles,
            average_speed_kmh=round(avg_speed_kmh, 3),
            average_waiting_time_s=round(avg_waiting_s, 3),
            queue_length=queue_length,
            throughput_veh=int(throughput_veh),
            co2_emissions_g=round(float(co2_g), 3),
            current_phase=self.safety_manager.current_phase,
            signal_state=self.safety_manager.current_state_string,
            is_yellow=self.safety_manager.is_in_yellow,
        )

    def step(self, action: int, decision_interval_s: int) -> Tuple[A1Metrics, bool]:
        if decision_interval_s <= 0:
            raise ValueError("decision_interval_s must be positive.")

        self.safety_manager.request_action(int(action))
        arrival_rates = self._lane_arrival_rates()

        total_throughput = 0
        total_co2_g = 0.0

        for _ in range(decision_interval_s):
            self._sim_time_s += 1.0
            active_phase = self.safety_manager.current_phase

            # Time-varying wave factor creates non-stationary demand across episode
            wave = 1.0 + 0.35 * np.sin(2.0 * np.pi * self._sim_time_s / 120.0)
            arrivals = self._rng.poisson(arrival_rates * wave).astype(np.float64)
            self._lane_queues = np.minimum(self._lane_queues + arrivals, self._max_lane_capacity)

            # Discharge vehicles according to active signal phase
            discharge_cap = self._phase_discharge_mask(active_phase)
            discharged_per_lane = np.minimum(self._lane_queues, discharge_cap)
            self._lane_queues = np.maximum(0.0, self._lane_queues - discharged_per_lane)
            tick_throughput = int(round(float(np.sum(discharged_per_lane))))
            total_throughput += tick_throughput

            # Update per-lane waiting time: red/blocked lanes accumulate wait, green lanes drain wait
            for idx in range(len(self._lane_queues)):
                if discharge_cap[idx] > 0.0:
                    self._lane_waiting_s[idx] = max(
                        0.0, self._lane_waiting_s[idx] * 0.72 + self._lane_queues[idx] * 0.15
                    )
                else:
                    self._lane_waiting_s[idx] += self._lane_queues[idx]

            # Compute tick speed and CO2 estimate
            total_v = float(np.sum(self._lane_queues))
            ratio = min(total_v / (self._max_lane_capacity * 0.6), 1.0) if total_v > 0 else 0.0
            tick_speed = max(2.0, self.junction_config.max_speed_mps * 3.6 * (1.0 - 0.88 * ratio))
            total_co2_g += self._estimate_co2_g(tick_throughput, tick_speed)

            self.safety_manager.advance_time(1.0)

        ended = self._sim_time_s >= self.episode_duration_s
        return self._build_metrics(total_throughput, total_co2_g), ended

    def close(self) -> None:
        return None


class SumoTraCIBackend(BaseTrafficBackend):
    """Real SUMO/TraCI backend for EcoTwin junction control.

    Key integration guarantees:
      - Deduplicates `traci.trafficlight.getControlledLanes(junction_id)` so
        vehicles on A1's 3 incoming lanes are NEVER triple-counted.
      - Uses `SafeSignalTransitionManager` so the RL agent can never jump
        directly into a yellow phase or skip yellow clearance.
      - Blocks live startup if the junction has unverified safety flags (such
        as A1's linkIndex=6) unless `allow_unverified_safety=True` is passed.
      - Converts SUMO CO2 emissions from mg/s to grams per step.
      - Properly manages single-instance TraCI connection lifecycle with label
        isolation and safe teardown in `close()`.
    """

    data_source: str = "sumo"

    def __init__(
        self,
        junction_config: JunctionConfig,
        sumo_config_path: str | Path,
        sumo_binary: str = "sumo",
        traci_label: str = "ecotwin_rl",
        allow_unverified_safety: bool = False,
    ) -> None:
        super().__init__(junction_config)
        self.sumo_config_path = Path(sumo_config_path)
        self.sumo_binary = sumo_binary
        self.traci_label = traci_label
        self.allow_unverified_safety = allow_unverified_safety
        self._conn = None
        self._started = False
        self._prev_lane_vehicles: Set[str] = set()
        self._controlled_lanes: List[str] = []

    def _validate_before_start(self) -> None:
        if not self.safety_manager.safety_report.is_fully_verified and not self.allow_unverified_safety:
            warnings_text = "; ".join(self.safety_manager.safety_report.warnings)
            raise RuntimeError(
                f"Blocked SUMO startup for junction {self.junction_config.junction_id} "
                f"due to unverified signal safety: {warnings_text}. "
                "Verify the signal program with Member 1 or explicitly set "
                "allow_unverified_safety=True for supervised debugging only."
            )
        if not self.sumo_config_path.exists():
            raise FileNotFoundError(
                f"SUMO configuration file not found: {self.sumo_config_path}. "
                "Ensure Member 1's traffic_simulation/ directory is present."
            )

    def _resolve_sumo_binary(self) -> str:
        import sumolib

        return sumolib.checkBinary(self.sumo_binary)

    def _get_traci_module(self):
        import traci

        return traci

    def reset(self, seed: int) -> A1Metrics:
        self.close()
        self._validate_before_start()

        traci = self._get_traci_module()
        binary = self._resolve_sumo_binary()
        cmd = [
            binary,
            "-c",
            str(self.sumo_config_path),
            "--seed",
            str(int(seed)),
            "--no-step-log",
            "true",
        ]
        traci.start(cmd, label=self.traci_label)
        self._conn = traci.getConnection(self.traci_label)
        self._started = True

        jid = self.junction_config.junction_id
        if jid not in self._conn.trafficlight.getIDList():
            self.close()
            raise ValueError(f"Junction '{jid}' not found in SUMO traffic lights.")

        # Deduplicate controlled lanes to avoid triple-counting vehicles at A1
        self._controlled_lanes = sorted(set(self._conn.trafficlight.getControlledLanes(jid)))
        self.safety_manager.reset(initial_action=0)
        self._conn.trafficlight.setPhase(jid, self.safety_manager.current_phase)
        self._prev_lane_vehicles = self._collect_lane_vehicle_ids()

        return self._collect_metrics(throughput_veh=0, co2_g=0.0)

    def _collect_lane_vehicle_ids(self) -> Set[str]:
        vehicle_ids: Set[str] = set()
        for lane_id in self._controlled_lanes:
            vehicle_ids.update(self._conn.lane.getLastStepVehicleIDs(lane_id))
        return vehicle_ids

    def _collect_metrics(self, throughput_veh: int, co2_g: float) -> A1Metrics:
        jid = self.junction_config.junction_id
        vehicle_ids = self._collect_lane_vehicle_ids()
        vehicle_count = len(vehicle_ids)

        if vehicle_count > 0:
            speeds_mps = [self._conn.vehicle.getSpeed(vid) for vid in vehicle_ids]
            waits_s = [self._conn.vehicle.getWaitingTime(vid) for vid in vehicle_ids]
            avg_speed_kmh = (sum(speeds_mps) / vehicle_count) * 3.6
            avg_waiting_s = sum(waits_s) / vehicle_count
        else:
            avg_speed_kmh = self.junction_config.max_speed_mps * 3.6
            avg_waiting_s = 0.0

        queue_length = sum(
            self._conn.lane.getLastStepHaltingNumber(lane_id)
            for lane_id in self._controlled_lanes
        )

        return A1Metrics(
            simulation_time_s=float(self._conn.simulation.getTime()),
            vehicle_count=vehicle_count,
            average_speed_kmh=round(avg_speed_kmh, 3),
            average_waiting_time_s=round(avg_waiting_s, 3),
            queue_length=int(queue_length),
            throughput_veh=int(throughput_veh),
            co2_emissions_g=round(co2_g, 3),
            current_phase=int(self._conn.trafficlight.getPhase(jid)),
            signal_state=str(self._conn.trafficlight.getRedYellowGreenState(jid)),
            is_yellow=self.safety_manager.is_in_yellow,
        )

    def step(self, action: int, decision_interval_s: int) -> Tuple[A1Metrics, bool]:
        if not self._started or self._conn is None:
            raise RuntimeError("SumoTraCIBackend.step() called before reset().")
        if decision_interval_s <= 0:
            raise ValueError("decision_interval_s must be positive.")

        jid = self.junction_config.junction_id
        target_phase, _ = self.safety_manager.request_action(int(action))
        self._conn.trafficlight.setPhase(jid, target_phase)

        total_throughput = 0
        total_co2_g = 0.0
        ended = False

        for _ in range(decision_interval_s):
            self._conn.simulationStep()
            current_vehicles = self._collect_lane_vehicle_ids()

            # Throughput: vehicles present on incoming lanes before tick that exited
            exited = self._prev_lane_vehicles - current_vehicles
            total_throughput += len(exited)
            self._prev_lane_vehicles = current_vehicles

            # SUMO getCO2Emission returns mg/s; divide by 1000.0 for grams/step
            tick_co2_mg = sum(
                self._conn.vehicle.getCO2Emission(vid) for vid in current_vehicles
            )
            total_co2_g += tick_co2_mg / 1000.0

            next_phase = self.safety_manager.advance_time(1.0)
            if next_phase != self._conn.trafficlight.getPhase(jid):
                self._conn.trafficlight.setPhase(jid, next_phase)

            if self._conn.simulation.getMinExpectedNumber() <= 0:
                ended = True
                break

        metrics = self._collect_metrics(total_throughput, total_co2_g)
        return metrics, ended

    def close(self) -> None:
        if self._started and self._conn is not None:
            try:
                self._conn.close()
            finally:
                self._conn = None
                self._started = False
                self._prev_lane_vehicles = set()
