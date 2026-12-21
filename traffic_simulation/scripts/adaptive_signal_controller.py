import traci
from signal_controller import SignalController


class AdaptiveSignalController:

    def __init__(self):
        self.controller = SignalController()

        self.minimum_waiting_threshold = 3
        self.minimum_green_time = 5
        self.maximum_green_time = 50

        self.extension_time = 5
        self.decision_cooldown = 5

        self.last_adjustment_time = {}

    def select_junction(self):

        states = self.controller.get_all_traffic_states()

        if not states:
            return None

        selected = max(
            states,
            key=lambda x: x["waiting_vehicles"]
        )

        if selected["waiting_vehicles"] >= self.minimum_waiting_threshold:
            return selected

        return None

    def optimize_signals(self):

        selected = self.select_junction()

        if selected is None:
            return

        junction_id = selected["junction_id"]

        current_time = traci.simulation.getTime()

        current_phase = traci.trafficlight.getPhase(junction_id)

        signal_state = traci.trafficlight.getRedYellowGreenState(
            junction_id
        )

        # Only adjust green phases
        if not any(char in "Gg" for char in signal_state):
            return

        phase_duration = traci.trafficlight.getSpentDuration(
            junction_id
        )

        # Enforce minimum green time
        if phase_duration < self.minimum_green_time:
            return

        # Prevent frequent adjustments
        last_adjustment = self.last_adjustment_time.get(
            junction_id, -999
        )

        if current_time - last_adjustment < self.decision_cooldown:
            return

        next_switch = traci.trafficlight.getNextSwitch(junction_id)

        remaining_time = next_switch - current_time

        # Extend green duration within configured limits
        extension = min(
            self.extension_time,
            max(0, self.maximum_green_time - phase_duration)
        )

        if extension <= 0:
            return

        new_duration = remaining_time + extension

        traci.trafficlight.setPhaseDuration(
            junction_id,
            new_duration
        )

        self.last_adjustment_time[junction_id] = current_time

        print(
            f"Adaptive control: Junction {junction_id}, "
            f"phase {current_phase}, "
            f"green extended by {extension} seconds"
        )