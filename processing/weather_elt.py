import json
import uuid
from pathlib import Path
from datetime import datetime, timezone

import duckdb


BRONZE_DIR = Path("data/bronze/weather")
DB_PATH = Path("data/gold/weather_analytics.duckdb")
LINEAGE_FILE = Path("data/lineage/weather_elt_runs.json")


def extract_and_load(connection):

    bronze_files = sorted(BRONZE_DIR.glob("*.json"))

    if not bronze_files:
        raise FileNotFoundError("No Bronze files found.")

    raw_records = []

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

            raw_records.append((
                data["city"],
                str(raw["latitude"]),
                str(raw["longitude"]),
                timestamp,
                None if temperature is None else str(temperature),
                None if rain is None else str(rain),
                data["ingestion_timestamp"],
                data["source"]
            ))

    connection.execute("""
        CREATE OR REPLACE TABLE raw_weather_staging (
            city VARCHAR,
            latitude VARCHAR,
            longitude VARCHAR,
            observation_time VARCHAR,
            temperature_c VARCHAR,
            precipitation_mm VARCHAR,
            ingestion_timestamp VARCHAR,
            source VARCHAR
        )
    """)

    connection.executemany("""
        INSERT INTO raw_weather_staging
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, raw_records)

    print(f"Raw records loaded: {len(raw_records)}")

    return len(raw_records), [f.name for f in bronze_files]


def transform_using_sql(connection):

    connection.execute("""
        CREATE OR REPLACE TEMP TABLE valid_weather_records AS

        WITH converted AS (
            SELECT
                city,
                TRY_CAST(latitude AS DOUBLE) AS latitude,
                TRY_CAST(longitude AS DOUBLE) AS longitude,
                TRY_CAST(observation_time AS TIMESTAMP)
                    AS observation_time,
                TRY_CAST(temperature_c AS DOUBLE)
                    AS temperature_c,
                TRY_CAST(precipitation_mm AS DOUBLE)
                    AS precipitation_mm,
                TRY_CAST(ingestion_timestamp AS TIMESTAMPTZ)
                    AS ingestion_timestamp,
                source
            FROM raw_weather_staging
        )

        SELECT *
        FROM converted
        WHERE observation_time IS NOT NULL
          AND latitude BETWEEN -90 AND 90
          AND longitude BETWEEN -180 AND 180
          AND ingestion_timestamp IS NOT NULL
          AND (temperature_c IS NULL
               OR temperature_c BETWEEN -90 AND 60)
          AND (precipitation_mm IS NULL
               OR precipitation_mm >= 0)
          AND city IS NOT NULL
          AND source IS NOT NULL
    """)

    valid_count = connection.execute("""
        SELECT COUNT(*)
        FROM valid_weather_records
    """).fetchone()[0]

    connection.execute("""
        CREATE OR REPLACE TABLE elt_weather_hourly AS

        WITH ranked_records AS (
            SELECT
                *,
                ROW_NUMBER() OVER (
                    PARTITION BY city, observation_time, source
                    ORDER BY ingestion_timestamp DESC
                ) AS row_number
            FROM valid_weather_records
        )

        SELECT
            city,
            latitude,
            longitude,
            observation_time,
            temperature_c,
            precipitation_mm,
            ingestion_timestamp,
            source
        FROM ranked_records
        WHERE row_number = 1
    """)

    output_count = connection.execute("""
        SELECT COUNT(*)
        FROM elt_weather_hourly
    """).fetchone()[0]

    duplicates_removed = valid_count - output_count

    print(f"Valid records: {valid_count}")
    print(f"Duplicates removed: {duplicates_removed}")
    print(f"Clean records after SQL transformation: {output_count}")

    return valid_count, output_count, duplicates_removed


def save_lineage(run_record):

    LINEAGE_FILE.parent.mkdir(parents=True, exist_ok=True)

    if LINEAGE_FILE.exists():
        with LINEAGE_FILE.open("r", encoding="utf-8") as file:
            history = json.load(file)
    else:
        history = []

    history.append(run_record)

    with LINEAGE_FILE.open("w", encoding="utf-8") as file:
        json.dump(history, file, indent=4)


def main():

    run_id = str(uuid.uuid4())
    start_time = datetime.now(timezone.utc)

    run_record = {
        "run_id": run_id,
        "pipeline_name": "weather_elt",
        "started_at": start_time.isoformat(),
        "status": "RUNNING",
        "source": "Open-Meteo",
        "source_files": [],
        "input_records": 0,
        "valid_records": 0,
        "output_records": 0,
        "invalid_records": 0,
        "duplicates_removed": 0,
        "duration_seconds": None,
        "error": None
    }

    connection = None

    print(f"Starting ELT pipeline... Run ID: {run_id}")

    try:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)

        connection = duckdb.connect(str(DB_PATH))

        input_count, source_files = extract_and_load(connection)

        valid_count, output_count, duplicates_removed = (
            transform_using_sql(connection)
        )

        run_record.update({
            "status": "SUCCESS",
            "source_files": source_files,
            "input_records": input_count,
            "valid_records": valid_count,
            "output_records": output_count,
            "invalid_records": input_count - valid_count,
            "duplicates_removed": duplicates_removed
        })

        print("ELT pipeline completed successfully!")

    except Exception as error:

        run_record["status"] = "FAILED"
        run_record["error"] = str(error)

        print(f"ELT pipeline failed: {error}")

        raise

    finally:

        if connection is not None:
            connection.close()

        end_time = datetime.now(timezone.utc)

        run_record["ended_at"] = end_time.isoformat()
        run_record["duration_seconds"] = round(
            (end_time - start_time).total_seconds(), 3
        )

        save_lineage(run_record)

        print(f"Lineage saved: {LINEAGE_FILE}")


if __name__ == "__main__":
    main()