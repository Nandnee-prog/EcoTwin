import traci
import sumolib
import csv
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parents[1]

CONFIG_FILE = BASE_DIR / "config" / "eco_twin.sumocfg"

OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_FILE = OUTPUT_DIR / "traffic_data.csv"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Find SUMO GUI
sumo_binary = sumolib.checkBinary("sumo-gui")

# Calculate total road lane length (excluding internal junction lanes)
def calculate_network_length():
    total_length = 0

    for lane_id in traci.lane.getIDList():
        if not lane_id.startswith(":"):
            total_length += traci.lane.getLength(lane_id)

    return total_length


def main():

    print("Starting Eco Twin Traffic Monitor...")

    traci.start([
        sumo_binary,
        "-c", str(CONFIG_FILE),
        "--start"
    ])

    network_length = calculate_network_length()

    with open(OUTPUT_FILE, "w", newline="") as csvfile:

        writer = csv.writer(csvfile)

        writer.writerow([
            "simulation_time",
            "vehicle_count",
            "average_speed_kmh",
            "traffic_density_veh_per_lane_km",
            "average_waiting_time",
            "halting_vehicles"
        ])

        while traci.simulation.getMinExpectedNumber() > 0:

            traci.simulationStep()

            vehicle_ids = traci.vehicle.getIDList()

            vehicle_count = len(vehicle_ids)

            if vehicle_count > 0:

                speeds = [
                    traci.vehicle.getSpeed(vehicle_id)
                    for vehicle_id in vehicle_ids
                ]

                waiting_times = [
                    traci.vehicle.getWaitingTime(vehicle_id)
                    for vehicle_id in vehicle_ids
                ]

                average_speed = sum(speeds) / vehicle_count

                average_waiting = (
                    sum(waiting_times) / vehicle_count
                )

                halting_vehicles = sum(
                    1 for speed in speeds if speed < 0.1
                )

            else:
                average_speed = 0
                average_waiting = 0
                halting_vehicles = 0

            # Convert m/s to km/h
            average_speed_kmh = average_speed * 3.6

            # Network-wide density in vehicles per lane-km
            density = (
                vehicle_count / (network_length / 1000)
                if network_length > 0 else 0
            )

            simulation_time = traci.simulation.getTime()

            writer.writerow([
                simulation_time,
                vehicle_count,
                round(average_speed_kmh, 2),
                round(density, 2),
                round(average_waiting, 2),
                halting_vehicles
            ])

            print(
                f"Time: {simulation_time:.0f}s | "
                f"Vehicles: {vehicle_count} | "
                f"Speed: {average_speed_kmh:.2f} km/h | "
                f"Halting: {halting_vehicles}"
            )

    traci.close()

    print("\nSimulation completed!")
    print(f"Traffic data saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()