import traci
import csv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "output"

SCENARIOS = {
    "LOW": BASE_DIR / "config" / "low_traffic.sumocfg",
    "MEDIUM": BASE_DIR / "config" / "medium_traffic.sumocfg",
    "HIGH": BASE_DIR / "config" / "high_traffic.sumocfg"
}

OUTPUT_FILE = OUTPUT_DIR / "scenario_comparison.csv"

FREE_FLOW_SPEED = 50.0


def detect_congestion(speed, vehicle_count, halting):

    if vehicle_count == 0:
        return "NO TRAFFIC"

    speed_ratio = speed / FREE_FLOW_SPEED
    halting_ratio = halting / vehicle_count

    if speed_ratio < 0.50 or halting_ratio >= 0.25:
        return "HIGH"
    elif speed_ratio < 0.75 or halting_ratio >= 0.10:
        return "MODERATE"
    return "LOW"


def run_scenario(name, config_file):

    print(f"\nRunning {name} traffic scenario...")

    traci.start(["sumo", "-c", str(config_file)])

    speed_total = 0
    waiting_total = 0
    vehicle_observations = 0

    max_vehicles = 0
    max_halting = 0
    halting_total = 0

    congestion_counts = {
        "LOW": 0,
        "MODERATE": 0,
        "HIGH": 0,
        "NO TRAFFIC": 0
    }

    simulation_steps = 0

    try:
        while traci.simulation.getMinExpectedNumber() > 0:

            traci.simulationStep()

            vehicles = traci.vehicle.getIDList()
            vehicle_count = len(vehicles)

            speeds = [
                traci.vehicle.getSpeed(v)
                for v in vehicles
            ]

            waiting_times = [
                traci.vehicle.getWaitingTime(v)
                for v in vehicles
            ]

            halting = sum(speed <= 0.1 for speed in speeds)

            if vehicle_count > 0:
                speed_total += sum(speeds)
                waiting_total += sum(waiting_times)
                vehicle_observations += vehicle_count

            max_vehicles = max(max_vehicles, vehicle_count)
            max_halting = max(max_halting, halting)
            halting_total += halting

            average_speed = (
                sum(speeds) / vehicle_count * 3.6
                if vehicle_count else 0
            )

            level = detect_congestion(
                average_speed,
                vehicle_count,
                halting
            )

            congestion_counts[level] += 1
            simulation_steps += 1

    finally:
        traci.close()

    average_speed = (
        speed_total / vehicle_observations * 3.6
        if vehicle_observations else 0
    )

    average_waiting = (
        waiting_total / vehicle_observations
        if vehicle_observations else 0
    )

    average_halting = (
        halting_total / simulation_steps
        if simulation_steps else 0
    )

    high_percentage = (
        congestion_counts["HIGH"] / simulation_steps * 100
        if simulation_steps else 0
    )

    moderate_percentage = (
        congestion_counts["MODERATE"] / simulation_steps * 100
        if simulation_steps else 0
    )

    low_percentage = (
        congestion_counts["LOW"] / simulation_steps * 100
        if simulation_steps else 0
    )

    return {
        "scenario": name,
        "average_speed_kmh": round(average_speed, 2),
        "maximum_vehicles": max_vehicles,
        "maximum_halting_vehicles": max_halting,
        "average_halting_vehicles": round(average_halting, 2),
        "average_waiting_time": round(average_waiting, 2),
        "high_congestion_percentage": round(high_percentage, 2),
        "moderate_congestion_percentage": round(moderate_percentage, 2),
        "low_congestion_percentage": round(low_percentage, 2),
        "simulation_steps": simulation_steps
    }


def main():

    OUTPUT_DIR.mkdir(exist_ok=True)

    results = []

    for name, config in SCENARIOS.items():

        if not config.exists():
            print(f"Configuration not found: {config}")
            return

        results.append(run_scenario(name, config))

    with open(OUTPUT_FILE, "w", newline="") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )

        writer.writeheader()
        writer.writerows(results)

    print("\n========== SCENARIO COMPARISON ==========")

    for result in results:
        print(result)

    print("\nComparison saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
