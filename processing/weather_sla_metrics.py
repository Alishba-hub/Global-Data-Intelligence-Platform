
import json
from pathlib import Path
from statistics import mean


LINEAGE_FILE = Path("data/lineage/weather_elt_runs.json")

# Our initial project targets
TARGET_SUCCESS_RATE = 99.0
TARGET_INVALID_RATE = 1.0
TARGET_DURATION_SECONDS = 120.0


def main():

    if not LINEAGE_FILE.exists():
        raise FileNotFoundError("Pipeline lineage file not found.")

    with LINEAGE_FILE.open("r", encoding="utf-8") as file:
        runs = json.load(file)

    if not runs:
        print("No pipeline runs available.")
        return

    total_runs = len(runs)

    successful_runs = sum(
        1 for run in runs if run["status"] == "SUCCESS"
    )

    failed_runs = sum(
        1 for run in runs if run["status"] == "FAILED"
    )

    success_rate = (successful_runs / total_runs) * 100

    durations = [
        run["duration_seconds"]
        for run in runs
        if run.get("duration_seconds") is not None
    ]

    average_duration = mean(durations) if durations else 0

    total_input = sum(run["input_records"] for run in runs)
    total_invalid = sum(run["invalid_records"] for run in runs)
    total_duplicates = sum(run["duplicates_removed"] for run in runs)
    total_output = sum(run["output_records"] for run in runs)

    invalid_rate = (
        (total_invalid / total_input) * 100
        if total_input else 0
    )

    duplicate_rate = (
        (total_duplicates / total_input) * 100
        if total_input else 0
    )

    print("\n========== WEATHER PIPELINE RELIABILITY REPORT ==========")

    print(f"Total runs: {total_runs}")
    print(f"Successful runs: {successful_runs}")
    print(f"Failed runs: {failed_runs}")

    print(f"\nSuccess rate: {success_rate:.2f}%")
    print(f"Average execution time: {average_duration:.3f} seconds")

    print(f"\nTotal input records: {total_input}")
    print(f"Total valid records: {total_input - total_invalid}")
    print(f"Total invalid records: {total_invalid}")
    print(f"Invalid record rate: {invalid_rate:.2f}%")
    print(f"Duplicates removed: {total_duplicates}")
    print(f"Duplicate rate: {duplicate_rate:.2f}%")
    print(f"Final output records: {total_output}")

    print("\n========== SLO CHECKS ==========")

    print(
        f"Success rate target >= {TARGET_SUCCESS_RATE}%: "
        f"{'PASS' if success_rate >= TARGET_SUCCESS_RATE else 'FAIL'}"
    )

    print(
        f"Invalid record target <= {TARGET_INVALID_RATE}%: "
        f"{'PASS' if invalid_rate <= TARGET_INVALID_RATE else 'FAIL'}"
    )

    print(
        f"Average duration target <= {TARGET_DURATION_SECONDS}s: "
        f"{'PASS' if average_duration <= TARGET_DURATION_SECONDS else 'FAIL'}"
    )


if __name__ == "__main__":
    main()
