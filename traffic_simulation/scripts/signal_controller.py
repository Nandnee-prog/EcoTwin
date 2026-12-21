import traci


class SignalController:

    def __init__(self):
        self.signal_ids = ["A1", "B0", "B1", "C1"]

    def get_phase_count(self, junction_id):
        programs = traci.trafficlight.getAllProgramLogics(junction_id)
        current_program = traci.trafficlight.getProgram(junction_id)

        logic = next(
            program for program in programs
            if program.programID == current_program
        )

        return len(logic.phases)

    def get_traffic_state(self, junction_id):
        if junction_id not in traci.trafficlight.getIDList():
            raise ValueError(f"Invalid traffic signal: {junction_id}")

        lanes = set(
            traci.trafficlight.getControlledLanes(junction_id)
        )

        vehicle_count = sum(
            traci.lane.getLastStepVehicleNumber(lane)
            for lane in lanes
        )

        waiting_vehicles = sum(
            traci.lane.getLastStepHaltingNumber(lane)
            for lane in lanes
        )

        return {
            "junction_id": junction_id,
            "vehicle_count": vehicle_count,
            "waiting_vehicles": waiting_vehicles,
            "current_phase": traci.trafficlight.getPhase(junction_id),
            "signal_state": traci.trafficlight.getRedYellowGreenState(
                junction_id
            )
        }

    def change_phase(self, junction_id, phase):
        if junction_id not in traci.trafficlight.getIDList():
            raise ValueError(f"Invalid traffic signal: {junction_id}")

        phase_count = self.get_phase_count(junction_id)

        if not isinstance(phase, int) or isinstance(phase, bool):
            raise ValueError("Phase must be an integer.")

        if not 0 <= phase < phase_count:
            raise ValueError(
                f"Invalid phase {phase}. Available phases: "
                f"0 to {phase_count - 1}"
            )

        traci.trafficlight.setPhase(junction_id, phase)

        print(f"Signal {junction_id} changed to phase {phase}")

    def get_all_traffic_states(self):
        return [
            self.get_traffic_state(junction_id)
            for junction_id in self.signal_ids
        ]