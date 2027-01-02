"""Reusable TraCI observation helper for junction A1.

Important contract notes:
- Uses an ALREADY ACTIVE TraCI connection; NEVER starts or closes SUMO.
- Does NOT change any traffic-light phase or duration.
- Does NOT include CO2 emissions (kept out of the observation vector pending
  Member 2 confirmation).
- Reports halted vehicle counts (number of stopped vehicles with speed < 0.1 m/s),
  NOT physical queue length in metres.
- Covers ONLY the three unique incoming lanes of junction A1:
  A2A1_0 (North), B1A1_0 (East), and A0A1_0 (South).
"""

import traci


JUNCTION_ID = "A1"
A1_INCOMING_LANES = ("A2A1_0", "B1A1_0", "A0A1_0")


def _get_verified_lanes(junction_id=JUNCTION_ID, expected_lanes=A1_INCOMING_LANES):
    """Return deduplicated incoming lane IDs verified against TraCI."""
    controlled = set(traci.trafficlight.getControlledLanes(junction_id))
    expected = set(expected_lanes)
    if controlled != expected:
        raise ValueError(
            f"Controlled lanes for {junction_id} ({sorted(controlled)}) "
            f"do not match expected incoming lanes ({sorted(expected)})."
        )
    return tuple(dict.fromkeys(expected_lanes))


def get_a1_observation(junction_id=JUNCTION_ID, expected_lanes=A1_INCOMING_LANES):
    """Collect A1 traffic observations through the active TraCI connection.

    TraCI methods used:
    - traci.simulation.getTime()                     -> simulation time (s)
    - traci.trafficlight.getControlledLanes(id)      -> verify unique lanes
    - traci.lane.getLastStepVehicleNumber(lane_id)   -> vehicles (count)
    - traci.lane.getLastStepMeanSpeed(lane_id)       -> mean speed (m/s)
    - traci.lane.getLastStepVehicleIDs(lane_id)      -> unique vehicle IDs
    - traci.vehicle.getWaitingTime(veh_id)           -> current waiting time (s)
    - traci.lane.getLastStepHaltingNumber(lane_id)   -> halted vehicles (count)
    - traci.trafficlight.getPhase(id)                -> signal phase index
    - traci.trafficlight.getRedYellowGreenState(id)  -> signal state string

    Empty-lane handling:
    - SUMO's getLastStepMeanSpeed() returns the lane speed limit on an empty lane;
      this helper returns 0.0 m/s when vehicle_count == 0.
    - Waiting time returns 0.0 s when a lane (or all of A1) has no vehicles.
    """
    if not traci.isLoaded():
        raise RuntimeError(
            "No active TraCI connection. Start SUMO before calling get_a1_observation()."
        )

    if junction_id not in traci.trafficlight.getIDList():
        raise ValueError(f"Invalid traffic signal: {junction_id}")

    lanes = _get_verified_lanes(junction_id, expected_lanes)
    sim_time_s = float(traci.simulation.getTime())

    vehicle_count_per_lane = {}
    average_speed_per_lane_m_s = {}
    average_waiting_time_per_lane_s = {}
    halted_vehicles_per_lane = {}

    weighted_speed_sum = 0.0
    unique_waiting_times = {}

    for lane_id in lanes:
        count = int(traci.lane.getLastStepVehicleNumber(lane_id))
        halted = int(traci.lane.getLastStepHaltingNumber(lane_id))

        vehicle_count_per_lane[lane_id] = count
        halted_vehicles_per_lane[lane_id] = halted

        if count > 0:
            mean_speed = float(traci.lane.getLastStepMeanSpeed(lane_id))
            if mean_speed < 0.0:
                mean_speed = 0.0
            average_speed_per_lane_m_s[lane_id] = mean_speed
            weighted_speed_sum += mean_speed * count
        else:
            average_speed_per_lane_m_s[lane_id] = 0.0

        veh_ids = tuple(dict.fromkeys(traci.lane.getLastStepVehicleIDs(lane_id)))
        if veh_ids:
            lane_wait_sum = 0.0
            for veh_id in veh_ids:
                wait_s = float(traci.vehicle.getWaitingTime(veh_id))
                lane_wait_sum += wait_s
                if veh_id not in unique_waiting_times:
                    unique_waiting_times[veh_id] = wait_s
            average_waiting_time_per_lane_s[lane_id] = lane_wait_sum / len(veh_ids)
        else:
            average_waiting_time_per_lane_s[lane_id] = 0.0

    vehicle_count_total = sum(vehicle_count_per_lane.values())
    halted_vehicles_total = sum(halted_vehicles_per_lane.values())

    average_speed_m_s = (
        weighted_speed_sum / vehicle_count_total if vehicle_count_total > 0 else 0.0
    )
    average_waiting_time_s = (
        sum(unique_waiting_times.values()) / len(unique_waiting_times)
        if unique_waiting_times
        else 0.0
    )

    current_phase = int(traci.trafficlight.getPhase(junction_id))
    signal_state = str(traci.trafficlight.getRedYellowGreenState(junction_id))

    return {
        "simulation_time_s": sim_time_s,
        "vehicle_count_total": vehicle_count_total,
        "vehicle_count_per_lane": vehicle_count_per_lane,
        "average_speed_m_s": average_speed_m_s,
        "average_speed_per_lane_m_s": average_speed_per_lane_m_s,
        "average_waiting_time_s": average_waiting_time_s,
        "average_waiting_time_per_lane_s": average_waiting_time_per_lane_s,
        "halted_vehicles_total": halted_vehicles_total,
        "halted_vehicles_per_lane": halted_vehicles_per_lane,
        "current_phase": current_phase,
        "signal_state": signal_state,
    }
