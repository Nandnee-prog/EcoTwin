"""Unit (mock) and real SUMO integration tests for a1_observation.py.

Clearly separates:
- MOCK TESTS: isolated edge-case verification (empty lanes, weighted averages,
  no start/close calls, inactive TraCI guard).
- REAL SUMO INTEGRATION TESTS: live headless SUMO run using
  traffic_simulation/config/signal_simulation.sumocfg.
"""

from pathlib import Path
from unittest.mock import MagicMock, patch
import math
import sys
import sumolib
import traci

SCRIPTS_DIR = Path(__file__).resolve().parent
BASE_DIR = SCRIPTS_DIR.parent
CONFIG_FILE = BASE_DIR / "config" / "signal_simulation.sumocfg"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import a1_observation as obs_mod


EXPECTED_KEYS = {
    "simulation_time_s",
    "vehicle_count_total",
    "vehicle_count_per_lane",
    "average_speed_m_s",
    "average_speed_per_lane_m_s",
    "average_waiting_time_s",
    "average_waiting_time_per_lane_s",
    "halted_vehicles_total",
    "halted_vehicles_per_lane",
    "current_phase",
    "signal_state",
}


def validate_observation_schema(obs):
    assert set(obs.keys()) == EXPECTED_KEYS, f"Unexpected keys: {set(obs.keys())}"
    lanes = list(obs_mod.A1_INCOMING_LANES)

    for field in (
        "vehicle_count_per_lane",
        "average_speed_per_lane_m_s",
        "average_waiting_time_per_lane_s",
        "halted_vehicles_per_lane",
    ):
        assert list(obs[field].keys()) == lanes, f"Lane mismatch in {field}"

    assert isinstance(obs["simulation_time_s"], (int, float)) and math.isfinite(obs["simulation_time_s"])
    assert isinstance(obs["vehicle_count_total"], int) and not isinstance(obs["vehicle_count_total"], bool)
    assert obs["vehicle_count_total"] >= 0
    assert isinstance(obs["halted_vehicles_total"], int) and not isinstance(obs["halted_vehicles_total"], bool)
    assert obs["halted_vehicles_total"] >= 0

    for lane_id in lanes:
        vc = obs["vehicle_count_per_lane"][lane_id]
        hv = obs["halted_vehicles_per_lane"][lane_id]
        sp = obs["average_speed_per_lane_m_s"][lane_id]
        wt = obs["average_waiting_time_per_lane_s"][lane_id]
        assert isinstance(vc, int) and not isinstance(vc, bool) and vc >= 0
        assert isinstance(hv, int) and not isinstance(hv, bool) and hv >= 0
        assert isinstance(sp, (int, float)) and math.isfinite(sp) and sp >= 0.0
        assert isinstance(wt, (int, float)) and math.isfinite(wt) and wt >= 0.0

    assert obs["vehicle_count_total"] == sum(obs["vehicle_count_per_lane"].values())
    assert obs["halted_vehicles_total"] == sum(obs["halted_vehicles_per_lane"].values())
    assert isinstance(obs["average_speed_m_s"], (int, float)) and math.isfinite(obs["average_speed_m_s"]) and obs["average_speed_m_s"] >= 0.0
    assert isinstance(obs["average_waiting_time_s"], (int, float)) and math.isfinite(obs["average_waiting_time_s"]) and obs["average_waiting_time_s"] >= 0.0
    assert isinstance(obs["current_phase"], int) and 0 <= obs["current_phase"] <= 3
    assert isinstance(obs["signal_state"], str) and len(obs["signal_state"]) == 9


def run_mock_tests():
    print("=== MOCK TESTS ===")

    # 1. Empty lanes return zeros without exception & never call start/close
    fake_traci = MagicMock()
    fake_traci.isLoaded.return_value = True
    fake_traci.trafficlight.getIDList.return_value = ("A1", "B0", "B1", "C1")
    fake_traci.trafficlight.getControlledLanes.return_value = (
        "A2A1_0", "A2A1_0", "A2A1_0",
        "B1A1_0", "B1A1_0", "B1A1_0",
        "A0A1_0", "A0A1_0", "A0A1_0",
    )
    fake_traci.simulation.getTime.return_value = 0.0
    fake_traci.lane.getLastStepVehicleNumber.return_value = 0
    fake_traci.lane.getLastStepHaltingNumber.return_value = 0
    fake_traci.lane.getLastStepMeanSpeed.return_value = 13.89  # SUMO speed limit on empty lane
    fake_traci.lane.getLastStepVehicleIDs.return_value = ()
    fake_traci.trafficlight.getPhase.return_value = 0
    fake_traci.trafficlight.getRedYellowGreenState.return_value = "GggrrrGGg"

    with patch.object(obs_mod, "traci", fake_traci):
        obs = obs_mod.get_a1_observation()
        validate_observation_schema(obs)
        assert obs["vehicle_count_total"] == 0
        assert obs["halted_vehicles_total"] == 0
        assert obs["average_speed_m_s"] == 0.0
        assert all(v == 0.0 for v in obs["average_speed_per_lane_m_s"].values())
        assert obs["average_waiting_time_s"] == 0.0
        assert all(v == 0.0 for v in obs["average_waiting_time_per_lane_s"].values())
        fake_traci.start.assert_not_called()
        fake_traci.close.assert_not_called()
        fake_traci.trafficlight.setPhase.assert_not_called()
        fake_traci.trafficlight.setPhaseDuration.assert_not_called()
    print("  [PASS] Mock empty-lane handling + no start/close/setPhase calls")

    # 2. Weighted average speed and waiting-time accuracy
    counts = {"A2A1_0": 2, "B1A1_0": 1, "A0A1_0": 0}
    halted = {"A2A1_0": 1, "B1A1_0": 0, "A0A1_0": 0}
    speeds = {"A2A1_0": 4.0, "B1A1_0": 10.0, "A0A1_0": 13.89}
    veh_ids = {"A2A1_0": ("v1", "v2"), "B1A1_0": ("v3",), "A0A1_0": ()}
    waits = {"v1": 6.0, "v2": 0.0, "v3": 3.0}

    fake_traci.reset_mock()
    fake_traci.isLoaded.return_value = True
    fake_traci.simulation.getTime.return_value = 25.0
    fake_traci.lane.getLastStepVehicleNumber.side_effect = lambda l: counts[l]
    fake_traci.lane.getLastStepHaltingNumber.side_effect = lambda l: halted[l]
    fake_traci.lane.getLastStepMeanSpeed.side_effect = lambda l: speeds[l]
    fake_traci.lane.getLastStepVehicleIDs.side_effect = lambda l: veh_ids[l]
    fake_traci.vehicle.getWaitingTime.side_effect = lambda v: waits[v]

    with patch.object(obs_mod, "traci", fake_traci):
        obs = obs_mod.get_a1_observation()
        validate_observation_schema(obs)
        assert obs["vehicle_count_total"] == 3
        assert obs["halted_vehicles_total"] == 1
        # Weighted speed = (4.0*2 + 10.0*1) / 3 = 6.0
        assert math.isclose(obs["average_speed_m_s"], 6.0, rel_tol=1e-9)
        assert obs["average_speed_per_lane_m_s"]["A0A1_0"] == 0.0
        # Average waiting = (6.0 + 0.0 + 3.0) / 3 = 3.0
        assert math.isclose(obs["average_waiting_time_s"], 3.0, rel_tol=1e-9)
        assert math.isclose(obs["average_waiting_time_per_lane_s"]["A2A1_0"], 3.0, rel_tol=1e-9)
        fake_traci.start.assert_not_called()
        fake_traci.close.assert_not_called()
    print("  [PASS] Mock weighted speed, waiting time, and deduplication")

    # 3. Inactive TraCI connection raises RuntimeError
    fake_traci.reset_mock()
    fake_traci.isLoaded.return_value = False
    with patch.object(obs_mod, "traci", fake_traci):
        try:
            obs_mod.get_a1_observation()
            raise AssertionError("Expected RuntimeError when TraCI is inactive")
        except RuntimeError:
            pass
    print("  [PASS] Mock inactive TraCI guard raises RuntimeError")


def run_real_sumo_tests():
    print("\n=== REAL SUMO INTEGRATION TESTS ===")
    sumo_binary = sumolib.checkBinary("sumo")
    steps_checked = 0
    seen_phases = set()
    seen_states = set()
    nonzero_veh_steps = 0
    nonzero_halt_steps = 0
    empty_a1_steps = 0
    sample_obs = None

    try:
        traci.start([sumo_binary, "-c", str(CONFIG_FILE)])

        for _ in range(150):
            traci.simulationStep()
            phase_before = traci.trafficlight.getPhase("A1")
            state_before = traci.trafficlight.getRedYellowGreenState("A1")

            obs = obs_mod.get_a1_observation()
            validate_observation_schema(obs)

            # Confirm read-only: phase and state unchanged by observation call
            assert obs["current_phase"] == phase_before
            assert obs["signal_state"] == state_before
            assert traci.trafficlight.getPhase("A1") == phase_before

            seen_phases.add(obs["current_phase"])
            seen_states.add(obs["signal_state"])
            if obs["vehicle_count_total"] > 0:
                nonzero_veh_steps += 1
                if sample_obs is None and obs["halted_vehicles_total"] > 0:
                    sample_obs = obs
            else:
                empty_a1_steps += 1
                assert obs["average_speed_m_s"] == 0.0
                assert obs["average_waiting_time_s"] == 0.0
            if obs["halted_vehicles_total"] > 0:
                nonzero_halt_steps += 1

            steps_checked += 1
    finally:
        if traci.isLoaded():
            traci.close()

    print(f"  [PASS] Checked {steps_checked} real SUMO steps (signal_simulation.sumocfg)")
    print(f"  Empty A1 steps handled cleanly: {empty_a1_steps}")
    print(f"  Steps with vehicles > 0: {nonzero_veh_steps}, halted > 0: {nonzero_halt_steps}")
    print(f"  Observed phases: {sorted(seen_phases)}")
    print(f"  Observed states: {sorted(seen_states)}")
    if sample_obs is not None:
        print(f"  Sample non-empty observation: {sample_obs}")


if __name__ == "__main__":
    run_mock_tests()
    run_real_sumo_tests()
    print("\nAll mock and real SUMO tests PASSED.")
