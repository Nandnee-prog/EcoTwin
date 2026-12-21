import traci
import pandas as pd
from pathlib import Path

from adaptive_signal_controller import AdaptiveSignalController


CONFIG_FILE = "traffic_simulation/config/high_traffic_signals.sumocfg"

OUTPUT_FILE = "traffic_simulation/output/signal_performance_comparison.csv"


def run_simulation(adaptive=False):

    traci.start(["sumo", "-c", CONFIG_FILE])

    controller = None

    if adaptive:
        controller = AdaptiveSignalController()

    speed_observations = []
    waiting_observations = []
    halted_observations = []

    completed_vehicles = 0

    while traci.simulation.getMinExpectedNumber() > 0:

        traci.simulationStep()

        # Apply adaptive signal control
        if adaptive:
            controller.optimize_signals()

        vehicle_ids = traci.vehicle.getIDList()

        for vehicle_id in vehicle_ids:

            speed = traci.vehicle.getSpeed(vehicle_id)
            waiting = traci.vehicle.getWaitingTime(vehicle_id)

            speed_observations.append(speed * 3.6)
            waiting_observations.append(waiting)

        # Count halted vehicles across the network
        halted = sum(
            traci.lane.getLastStepHaltingNumber(lane)
            for lane in traci.lane.getIDList()
        )

        halted_observations.append(halted)

        completed_vehicles = traci.simulation.getArrivedNumber() + completed_vehicles

    traci.close()

    return {
        "average_speed_kmh": (
            sum(speed_observations) / len(speed_observations)
            if speed_observations else 0
        ),

        "average_waiting_time_seconds": (
            sum(waiting_observations) / len(waiting_observations)
            if waiting_observations else 0
        ),

        "average_halted_vehicles": (
            sum(halted_observations) / len(halted_observations)
            if halted_observations else 0
        ),

        "maximum_halted_vehicles": (
            max(halted_observations)
            if halted_observations else 0
        ),

        "completed_vehicles": completed_vehicles
    }


def main():

    print("\n===== BASELINE SIMULATION =====")

    baseline = run_simulation(adaptive=False)

    print("\n===== ADAPTIVE SIMULATION =====")

    adaptive = run_simulation(adaptive=True)

    results = pd.DataFrame([
        {"scenario": "Baseline", **baseline},
        {"scenario": "Adaptive", **adaptive}
    ])

    Path("traffic_simulation/output").mkdir(
        parents=True,
        exist_ok=True
    )

    results.to_csv(OUTPUT_FILE, index=False)

    print("\n===== PERFORMANCE COMPARISON =====")
    print(results.to_string(index=False))

    print("\nResults saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()