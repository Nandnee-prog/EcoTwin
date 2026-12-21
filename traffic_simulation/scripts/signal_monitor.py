import traci
import csv
from pathlib import Path

CONFIG_FILE = "traffic_simulation/config/signal_simulation.sumocfg"
OUTPUT_FILE = "traffic_simulation/output/signal_data.csv"

Path("traffic_simulation/output").mkdir(parents=True, exist_ok=True)

traci.start(["sumo", "-c", CONFIG_FILE])

with open(OUTPUT_FILE, "w", newline="") as file:
    writer = csv.writer(file)

    writer.writerow([
        "simulation_time",
        "junction_id",
        "traffic_light_state",
        "controlled_lanes"
    ])

    while traci.simulation.getMinExpectedNumber() > 0:
        traci.simulationStep()

        current_time = traci.simulation.getTime()

        for junction_id in traci.trafficlight.getIDList():
            state = traci.trafficlight.getRedYellowGreenState(junction_id)

            lanes = traci.trafficlight.getControlledLanes(junction_id)

            writer.writerow([
                current_time,
                junction_id,
                state,
                len(lanes)
            ])

traci.close()

print("Traffic signal monitoring completed!")
print(f"Data saved to: {OUTPUT_FILE}")