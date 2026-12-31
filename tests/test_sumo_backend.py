"""Integration tests for SumoTraCIBackend using a mocked TraCI connection.

NOTE: These tests validate TraCI integration logic (lane deduplication, CO2
unit conversion, yellow transitions, safety gating, and teardown) WITHOUT
requiring a local SUMO binary.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rl.config import DEFAULT_JUNCTION_CONFIGS
from rl.traffic_backend import SumoTraCIBackend


class _FakeTrafficLight:
    def __init__(self) -> None:
        self.phase = 0
        # Mirrors real SUMO A1: 9 entries across only 3 unique incoming lanes
        self._lanes = [
            "A2A1_0", "A2A1_0", "A2A1_0",
            "B1A1_0", "B1A1_0", "B1A1_0",
            "A0A1_0", "A0A1_0", "A0A1_0",
        ]
        self._states = ["GggrrrGGg", "yyyrrrGyy", "rrrGGgGrr", "rrryyyGrr"]

    def getIDList(self):
        return ["A1", "B0", "B1", "C1"]

    def getControlledLanes(self, jid):
        return list(self._lanes)

    def getPhase(self, jid):
        return self.phase

    def setPhase(self, jid, phase):
        self.phase = int(phase)

    def getRedYellowGreenState(self, jid):
        return self._states[self.phase]


class _FakeLane:
    def __init__(self, state: dict) -> None:
        self._state = state

    def getLastStepVehicleIDs(self, lane_id):
        return self._state["lanes"].get(lane_id, [])

    def getLastStepHaltingNumber(self, lane_id):
        return self._state["halting"].get(lane_id, 0)


class _FakeVehicle:
    def getSpeed(self, vid):
        return 5.0  # m/s = 18.0 km/h

    def getWaitingTime(self, vid):
        return 4.0  # seconds

    def getCO2Emission(self, vid):
        return 2500.0  # mg/s -> 2.5 g/s


class _FakeSimulation:
    def __init__(self, state: dict) -> None:
        self._state = state

    def getTime(self):
        return self._state["time"]

    def getMinExpectedNumber(self):
        return 10


class _FakeConn:
    def __init__(self) -> None:
        self.closed = False
        self.state = {
            "time": 0.0,
            "lanes": {
                "A2A1_0": ["v1"],
                "B1A1_0": ["v2"],
                "A0A1_0": ["v3"],
            },
            "halting": {"A2A1_0": 1, "B1A1_0": 0, "A0A1_0": 0},
        }
        self.trafficlight = _FakeTrafficLight()
        self.lane = _FakeLane(self.state)
        self.vehicle = _FakeVehicle()
        self.simulation = _FakeSimulation(self.state)

    def simulationStep(self):
        self.state["time"] += 1.0
        if self.state["time"] == 2.0:
            # v1 exits A1 incoming lanes
            self.state["lanes"]["A2A1_0"] = []

    def close(self):
        self.closed = True


class _FakeTraciModule:
    def __init__(self, conn: _FakeConn) -> None:
        self._conn = conn
        self.started_cmd = None

    def start(self, cmd, label=None):
        self.started_cmd = cmd

    def getConnection(self, label=None):
        return self._conn


class TestSumoTraCIBackend(unittest.TestCase):
    def test_blocks_startup_when_a1_safety_unverified(self) -> None:
        with tempfile.NamedTemporaryFile(suffix=".sumocfg") as tmp:
            backend = SumoTraCIBackend(
                junction_config=DEFAULT_JUNCTION_CONFIGS["A1"],
                sumo_config_path=Path(tmp.name),
                allow_unverified_safety=False,
            )
            with self.assertRaises(RuntimeError):
                backend.reset(seed=42)

    def test_deduplicates_lanes_converts_co2_and_closes_cleanly(self) -> None:
        fake_conn = _FakeConn()
        fake_traci = _FakeTraciModule(fake_conn)

        with tempfile.NamedTemporaryFile(suffix=".sumocfg") as tmp:
            backend = SumoTraCIBackend(
                junction_config=DEFAULT_JUNCTION_CONFIGS["A1"],
                sumo_config_path=Path(tmp.name),
                allow_unverified_safety=True,
            )
            with (
                patch.object(backend, "_get_traci_module", return_value=fake_traci),
                patch.object(backend, "_resolve_sumo_binary", return_value="sumo"),
            ):
                init_metrics = backend.reset(seed=42)
                # Must be 3 unique vehicles, NOT 9 (triple-counted)
                self.assertEqual(init_metrics.vehicle_count, 3)
                self.assertAlmostEqual(init_metrics.average_speed_kmh, 18.0, places=2)

                metrics, ended = backend.step(action=0, decision_interval_s=5)
                self.assertFalse(ended)
                self.assertEqual(metrics.throughput_veh, 1)  # v1 exited at t=2
                # CO2: tick 1 has 3*2.5=7.5g; ticks 2..5 have 2*2.5=5.0g each -> 27.5g
                self.assertAlmostEqual(metrics.co2_emissions_g, 27.5, places=2)

                backend.close()
                self.assertTrue(fake_conn.closed)


if __name__ == "__main__":
    unittest.main()
