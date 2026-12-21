import csv
import matplotlib.pyplot as plt
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_FILE = BASE_DIR / "output" / "scenario_comparison.csv"
OUTPUT_DIR = BASE_DIR / "output" / "graphs"


def load_data():

    with open(INPUT_FILE, "r", newline="") as file:
        reader = csv.DictReader(file)
        return list(reader)


def create_graph(data, metric, title, ylabel, filename):

    scenarios = [row["scenario"] for row in data]
    values = [float(row[metric]) for row in data]

    plt.figure(figsize=(8, 5))

    plt.bar(scenarios, values)

    plt.title(title)
    plt.xlabel("Traffic Scenario")
    plt.ylabel(ylabel)

    plt.grid(axis="y", linestyle="--", alpha=0.5)

    for index, value in enumerate(values):
        plt.text(index, value, str(value), ha="center", va="bottom")

    plt.tight_layout()

    plt.savefig(OUTPUT_DIR / filename)
    plt.show()
    plt.close()


def main():

    if not INPUT_FILE.exists():
        print("Scenario comparison file not found!")
        return

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    data = load_data()

    if not data:
        print("No scenario data available!")
        return

    create_graph(
        data,
        "average_speed_kmh",
        "Average Traffic Speed",
        "Speed (km/h)",
        "average_speed.png"
    )

    create_graph(
        data,
        "maximum_vehicles",
        "Maximum Vehicle Count",
        "Number of Vehicles",
        "vehicle_count.png"
    )

    create_graph(
        data,
        "average_halting_vehicles",
        "Average Halting Vehicles",
        "Halting Vehicles",
        "halting_vehicles.png"
    )

    create_graph(
        data,
        "average_waiting_time",
        "Average Vehicle Waiting Time",
        "Waiting Time (seconds)",
        "waiting_time.png"
    )

    create_graph(
        data,
        "high_congestion_percentage",
        "High Congestion Percentage",
        "Congestion (%)",
        "high_congestion.png"
    )

    print("\nAll traffic graphs generated successfully!")
    print("Graph location:", OUTPUT_DIR)


if __name__ == "__main__":
    main()
