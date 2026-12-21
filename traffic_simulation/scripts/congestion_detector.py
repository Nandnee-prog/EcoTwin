import csv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_FILE = BASE_DIR / "output" / "traffic_data.csv"
OUTPUT_FILE = BASE_DIR / "output" / "traffic_analysis.csv"

FREE_FLOW_SPEED = 50.0


def detect_congestion(speed, vehicle_count, halting_vehicles):

    if vehicle_count == 0:
        return "NO TRAFFIC"

    speed_ratio = speed / FREE_FLOW_SPEED
    halting_ratio = halting_vehicles / vehicle_count

    if speed_ratio < 0.50 or halting_ratio >= 0.25:
        return "HIGH"

    elif speed_ratio < 0.75 or halting_ratio >= 0.10:
        return "MODERATE"

    else:
        return "LOW"


def main():

    if not INPUT_FILE.exists():
        print("Traffic data file not found!")
        return

    congestion_summary = {
        "LOW": 0,
        "MODERATE": 0,
        "HIGH": 0,
        "NO TRAFFIC": 0
    }

    total_steps = 0

    with open(INPUT_FILE, "r", newline="") as input_file:

        reader = csv.DictReader(input_file)

        if not reader.fieldnames:
            print("Traffic data file is empty!")
            return

        fieldnames = reader.fieldnames + ["congestion_level"]

        with open(OUTPUT_FILE, "w", newline="") as output_file:

            writer = csv.DictWriter(
                output_file,
                fieldnames=fieldnames
            )

            writer.writeheader()

            for row in reader:

                speed = float(row["average_speed_kmh"])
                vehicle_count = int(row["vehicle_count"])
                halting = int(row["halting_vehicles"])

                level = detect_congestion(
                    speed,
                    vehicle_count,
                    halting
                )

                row["congestion_level"] = level

                writer.writerow(row)

                congestion_summary[level] += 1
                total_steps += 1

                print(
                    f"Time: {row['simulation_time']}s | "
                    f"Vehicles: {vehicle_count} | "
                    f"Congestion: {level}"
                )

    print("\n========== CONGESTION SUMMARY ==========")

    if total_steps == 0:
        print("No simulation records found.")
        return

    for level, count in congestion_summary.items():

        percentage = (count / total_steps) * 100

        print(
            f"{level}: {count} steps "
            f"({percentage:.2f}%)"
        )

    most_common = max(
        congestion_summary,
        key=congestion_summary.get
    )

    print("\nTotal simulation steps:", total_steps)
    print("Most frequent congestion level:", most_common)

    print("\nAnalysis saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()