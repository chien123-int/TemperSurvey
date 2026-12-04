"""Run the TV1 Lagrange demo against the group's Open-Meteo CSV."""
from pathlib import Path
import pandas as pd
from lagrange import restore_three_hour_gap, forecast_next_hour

CSV_PATH = Path(__file__).resolve().parent / "weather.csv"


def main():
    df = pd.read_csv(CSV_PATH, sep=";", skiprows=4, encoding="latin1")
    temp = df["Temperature_2m (°C)"].astype(float).tolist()

    # Case 1: hide 3 consecutive hourly temperatures and restore them.
    gap_start = 1200
    restored = restore_three_hour_gap(temp, gap_start, node_count=6)
    actual = temp[gap_start:gap_start + 3]
    print("3-hour restoration case")
    for k, (pred, true) in enumerate(zip(restored, actual)):
        row = df.iloc[gap_start + k]
        print(f"{row['Date']} {row['Time']}: predicted={pred:.3f} C, actual={true:.3f} C, abs_error={abs(pred-true):.3f} C")

    # Case 2: forecast 1 hour ahead using only the history before the target.
    target_index = 1500
    history = temp[:target_index]
    prediction = forecast_next_hour(history, node_count=2)
    truth = temp[target_index]
    row = df.iloc[target_index]
    print("\n1-hour-ahead forecast case")
    print(f"{row['Date']} {row['Time']}: predicted={prediction:.3f} C, actual={truth:.3f} C, abs_error={abs(prediction-truth):.3f} C")


if __name__ == "__main__":
    main()
