
import json
from pathlib import Path

import duckdb


BRONZE_DIR = Path("data/bronze/weather")
DB_PATH = Path("data/gold/weather_analytics.duckdb")


def extract():
    records = []

    bronze_files = sorted(BRONZE_DIR.glob("*.json"))

    if not bronze_files:
        raise FileNotFoundError("No Bronze files found.")

    for bronze_file in bronze_files:
        with bronze_file.open("r", encoding="utf-8") as file:
            data = json.load(file)

        raw = data["raw_response"]
        hourly = raw["hourly"]

        for timestamp, temperature, rain in zip(
            hourly["time"],
            hourly["temperature_2m"],
            hourly["precipitation"],
            strict=True
        ):
            records.append({
                "city": data["city"],
                "latitude": raw["latitude"],
                "longitude": raw["longitude"],
                "observation_time": timestamp,
                "temperature_c": temperature,
                "precipitation_mm": rain,
                "ingestion_timestamp": data["ingestion_timestamp"],
                "source": data["source"]
            })

    return records


def transform(records):
    cleaned = {}

    for record in records:

        temperature = record["temperature_c"]
        rain = record["precipitation_mm"]

        if temperature is not None and not -90 <= temperature <= 60:
            continue

        if rain is not None and rain < 0:
            continue

        key = (
            record["city"],
            record["observation_time"],
            record["source"]
        )

        existing = cleaned.get(key)

        if (
            existing is None
            or record["ingestion_timestamp"] > existing["ingestion_timestamp"]
        ):
            cleaned[key] = record

    return list(cleaned.values())


def load(records):
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = duckdb.connect(str(DB_PATH))

    try:
        connection.execute("""
            CREATE OR REPLACE TABLE etl_weather_hourly (
                city VARCHAR,
                latitude DOUBLE,
                longitude DOUBLE,
                observation_time TIMESTAMP,
                temperature_c DOUBLE,
                precipitation_mm DOUBLE,
                ingestion_timestamp TIMESTAMPTZ,
                source VARCHAR
            )
        """)

        if records:
            connection.executemany("""
                INSERT INTO etl_weather_hourly VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?
                )
            """, [
                (
                    r["city"],
                    r["latitude"],
                    r["longitude"],
                    r["observation_time"],
                    r["temperature_c"],
                    r["precipitation_mm"],
                    r["ingestion_timestamp"],
                    r["source"]
                )
                for r in records
            ])

        count = connection.execute(
            "SELECT COUNT(*) FROM etl_weather_hourly"
        ).fetchone()[0]

        print(f"Records loaded into DuckDB: {count}")

    finally:
        connection.close()


def main():
    print("Starting ETL pipeline...")

    raw_records = extract()
    print(f"Records extracted: {len(raw_records)}")

    cleaned_records = transform(raw_records)
    print(f"Records after transformation: {len(cleaned_records)}")

    load(cleaned_records)

    print("ETL pipeline completed successfully!")


if __name__ == "__main__":
    main()
