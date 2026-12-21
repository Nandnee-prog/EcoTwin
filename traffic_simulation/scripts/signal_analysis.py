import pandas as pd
from pathlib import Path

INPUT_FILE = "traffic_simulation/output/signal_data.csv"
OUTPUT_FILE = "traffic_simulation/output/signal_analysis.csv"

df = pd.read_csv(INPUT_FILE)

results = []

for junction_id, group in df.groupby("junction_id"):

    states = "".join(group["traffic_light_state"].astype(str))

    total = len(states)

    green = sum(1 for char in states if char in "Gg")
    yellow = sum(1 for char in states if char in "Yy")
    red = sum(1 for char in states if char in "Rr")

    results.append({
        "junction_id": junction_id,
        "green_percentage": round(green / total * 100, 2),
        "yellow_percentage": round(yellow / total * 100, 2),
        "red_percentage": round(red / total * 100, 2)
    })

result_df = pd.DataFrame(results)

Path("traffic_simulation/output").mkdir(exist_ok=True)

result_df.to_csv(OUTPUT_FILE, index=False)

print("\nTRAFFIC SIGNAL ANALYSIS")
print(result_df.to_string(index=False))

print("\nAnalysis saved to:", OUTPUT_FILE)