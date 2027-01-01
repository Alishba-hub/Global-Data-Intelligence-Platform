
import json
from pathlib import Path

from pydantic import ValidationError
try:
    from processing.weather_contract import WeatherRecord
except ModuleNotFoundError:
    from weather_contract import WeatherRecord


BRONZE_DIR = Path("data/bronze/weather")
SILVER_DIR = Path("data/silver/weather")


def transform_weather_data():

    bronze_files = sorted(BRONZE_DIR.glob("*.json"))

    if not bronze_files:
        raise FileNotFoundError("No Bronze weather files found.")

    all_records = []

    for bronze_file in bronze_files:

        with bronze_file.open("r", encoding="utf-8") as file:
            bronze_data = json.load(file)

        raw = bronze_data["raw_response"]
        hourly = raw["hourly"]

        timestamps = hourly["time"]
        temperatures = hourly["temperature_2m"]
        precipitation = hourly["precipitation"]

        if not (
            len(timestamps)
            == len(temperatures)
            == len(precipitation)
        ):
            raise ValueError("Hourly arrays have different lengths.")

        for timestamp, temperature, rain in zip(
            timestamps,
            temperatures,
            precipitation,
            strict=True
        ):

            record = {
                "city": bronze_data["city"],
                "latitude": raw["latitude"],
                "longitude": raw["longitude"],
                "observation_time": timestamp,
                "temperature_c": temperature,
                "precipitation_mm": rain,
                "ingestion_timestamp": bronze_data["ingestion_timestamp"],
                "source": bronze_data["source"],
            }

            all_records.append(record)

    # Pydantic data contract validation
    valid_records = []
    invalid_records = []

    for record in all_records:

        try:
            validated = WeatherRecord(**record)

            # Convert validated model back to JSON-compatible dictionary
            if hasattr(validated, "model_dump"):
                validated_record = validated.model_dump(mode="json")
            else:
                validated_record = json.loads(validated.json())

            valid_records.append(validated_record)

        except ValidationError as error:
            invalid_records.append({
                "record": record,
                "errors": error.errors()
            })

    # Deduplication: keep latest ingestion for each observation
    unique_records = {}

    for record in valid_records:

        unique_key = (
            record["city"],
            record["observation_time"],
            record["source"]
        )

        existing = unique_records.get(unique_key)

        if (
            existing is None
            or record["ingestion_timestamp"] > existing["ingestion_timestamp"]
        ):
            unique_records[unique_key] = record

    silver_records = list(unique_records.values())

    # Sort chronologically
    silver_records.sort(key=lambda x: (
        x["city"],
        x["observation_time"]
    ))

    # Save Silver output
    SILVER_DIR.mkdir(parents=True, exist_ok=True)

    output_file = SILVER_DIR / "weather_silver.json"

    with output_file.open("w", encoding="utf-8") as file:
        json.dump(silver_records, file, indent=4)

    print("\n--- SILVER PIPELINE REPORT ---")
    print(f"Bronze files processed: {len(bronze_files)}")
    print(f"Total input records: {len(all_records)}")
    print(f"Valid records: {len(valid_records)}")
    print(f"Invalid records: {len(invalid_records)}")
    print(f"Duplicates removed: {len(valid_records) - len(silver_records)}")
    print(f"Final Silver records: {len(silver_records)}")
    print(f"Silver output: {output_file}")

    if invalid_records:
        print("\nSample validation error:")
        print(invalid_records[0]["errors"])


if __name__ == "__main__":
    transform_weather_data()
