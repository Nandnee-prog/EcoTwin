"""CO2 emission monitor for the three incoming lanes of junction A1.

Scope and limitations:
- Measures simulated CO2 emission *estimates* produced by SUMO's default
  emission model (not real-world tailpipe measurements).
- Covers ONLY the three unique incoming lanes of junction A1:
  A2A1_0 (North), B1A1_0 (East), and A0A1_0 (South).
- Does NOT include A1 internal junction lanes (:A1_*), outgoing lanes,
  or the rest of the network.
- Deduplicates lane IDs to prevent double-counting.
"""

from pathlib import Path
import csv
import sumolib
import traci


BASE_DIR = Path(__file__).resolve().parents[1]
CONFIG_FILE = BASE_DIR / "config" / "signal_simulation.sumocfg"
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_FILE = OUTPUT_DIR / "co2_emissions.csv"

JUNCTION_ID = "A1"
A1_INCOMING_LANES = ("A2A1_0", "B1A1_0", "A0A1_0")


def verify_incoming_lanes(junction_id, expected_lanes):
    """Verify expected incoming lanes match deduplicated controlled lanes."""
    controlled = set(traci.trafficlight.getControlledLanes(junction_id))
    expected = set(expected_lanes)
    if controlled != expected:
        raise ValueError(
            f"Controlled lanes for {junction_id} ({sorted(controlled)}) "
            f"do not match expected incoming lanes ({sorted(expected)})."
        )
    return tuple(dict.fromkeys(expected_lanes))


def run_monitor(config_file=CONFIG_FILE, output_file=OUTPUT_FILE):
    """Run one SUMO instance and record A1 incoming-lane CO2 emissions."""
    config_path = Path(config_file)
    output_path = Path(output_file)

    if not config_path.exists():
        raise FileNotFoundError(f"SUMO config file not found: {config_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    sumo_binary = sumolib.checkBinary("sumo")

    header = [
        "simulation_time_s",
        "step_length_s",
        "A2A1_0_co2_rate_mg_s",
        "B1A1_0_co2_rate_mg_s",
        "A0A1_0_co2_rate_mg_s",
        "A1_total_co2_rate_mg_s",
        "A2A1_0_co2_accumulated_mg",
        "B1A1_0_co2_accumulated_mg",
        "A0A1_0_co2_accumulated_mg",
        "A1_total_co2_accumulated_mg",
    ]

    accumulated_mg = {lane_id: 0.0 for lane_id in A1_INCOMING_LANES}
    steps_recorded = 0
    step_length_s = 0.0

    try:
        traci.start([sumo_binary, "-c", str(config_path)])
        lanes = verify_incoming_lanes(JUNCTION_ID, A1_INCOMING_LANES)
        step_length_s = float(traci.simulation.getDeltaT())

        with open(output_path, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(header)

            while traci.simulation.getMinExpectedNumber() > 0:
                traci.simulationStep()
                sim_time = float(traci.simulation.getTime())

                rates = {}
                for lane_id in lanes:
                    rate_mg_s = float(traci.lane.getCO2Emission(lane_id))
                    rates[lane_id] = rate_mg_s
                    accumulated_mg[lane_id] += rate_mg_s * step_length_s

                total_rate_mg_s = sum(rates.values())
                total_accumulated_mg = sum(accumulated_mg.values())

                writer.writerow([
                    round(sim_time, 3),
                    round(step_length_s, 3),
                    round(rates["A2A1_0"], 4),
                    round(rates["B1A1_0"], 4),
                    round(rates["A0A1_0"], 4),
                    round(total_rate_mg_s, 4),
                    round(accumulated_mg["A2A1_0"], 4),
                    round(accumulated_mg["B1A1_0"], 4),
                    round(accumulated_mg["A0A1_0"], 4),
                    round(total_accumulated_mg, 4),
                ])
                steps_recorded += 1

    finally:
        if traci.isLoaded():
            traci.close()

    total_a1_mg = sum(accumulated_mg.values())
    print("CO2 emission monitoring completed (A1 incoming lanes only).")
    print(f"Config: {config_path}")
    print(f"Output: {output_path}")
    print(f"Steps recorded: {steps_recorded} (step length: {step_length_s} s)")
    for lane_id in A1_INCOMING_LANES:
        print(f"  {lane_id}: {accumulated_mg[lane_id]:.4f} mg")
    print(f"  A1 total: {total_a1_mg:.4f} mg ({total_a1_mg / 1000.0:.4f} g)")


if __name__ == "__main__":
    run_monitor()
