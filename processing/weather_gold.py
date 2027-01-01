
import json
from pathlib import Path

import duckdb
import pandas as pd


SILVER_DIR = Path("data/silver/weather")
GOLD_DIR = Path("data/gold/weather")


def build_gold():

    # Find Silver files
    silver_files = sorted(SILVER_DIR.glob("*_silver.json"))

    if not silver_files:
        raise FileNotFoundError("No Silver files found.")

    # Read the latest Silver file
    silver_file = silver_files[-1]

    with silver_file.open("r", encoding="utf-8") as file:
        records = json.load(file)

    if not records:
        raise ValueError("Silver file contains no records.")

    # Register records as a queryable table
    df = pd.DataFrame(records)

    connection = duckdb.connect()
    connection.register("silver_weather", df)

    # SQL aggregation
    gold_df = connection.execute("""
        SELECT
            city,
            CAST(observation_time AS DATE) AS observation_date,
            ROUND(AVG(temperature_c), 2) AS avg_temperature_c,
            ROUND(MAX(temperature_c), 2) AS max_temperature_c,
            ROUND(MIN(temperature_c), 2) AS min_temperature_c,
            ROUND(SUM(precipitation_mm), 2) AS total_precipitation_mm,
            COUNT(*) AS observation_count

        FROM silver_weather

        GROUP BY city, CAST(observation_time AS DATE)

        ORDER BY observation_date
    """).df()

    connection.close()

    # Save Gold as Parquet
    GOLD_DIR.mkdir(parents=True, exist_ok=True)

    output_file = GOLD_DIR / "daily_weather_summary.parquet"

    gold_df.to_parquet(output_file, index=False)

    print("Gold aggregation completed!")
    print(gold_df.to_string(index=False))
    print(f"\nGold output: {output_file}")


if __name__ == "__main__":
    build_gold()
