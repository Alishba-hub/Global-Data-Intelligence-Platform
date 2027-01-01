
import duckdb

DB_PATH = "data/gold/weather_analytics.duckdb"

connection = duckdb.connect(DB_PATH)

print("\n--- RECORD COUNT COMPARISON ---")

print(connection.execute("""
    SELECT 'ETL' AS pipeline, COUNT(*) AS records
    FROM etl_weather_hourly

    UNION ALL

    SELECT 'ELT', COUNT(*)
    FROM elt_weather_hourly

    UNION ALL

    SELECT 'RAW STAGING', COUNT(*)
    FROM raw_weather_staging
""").fetchdf())


print("\n--- ETL VS ELT DATA DIFFERENCE ---")

print(connection.execute("""
    SELECT COUNT(*) AS differences
    FROM (
        SELECT * FROM etl_weather_hourly

        EXCEPT

        SELECT * FROM elt_weather_hourly
    )
""").fetchdf())


print("\n--- CITY SUMMARY ---")

print(connection.execute("""
    SELECT
        city,
        COUNT(*) AS total_records,
        ROUND(AVG(temperature_c), 2) AS avg_temperature,
        ROUND(MAX(temperature_c), 2) AS max_temperature,
        ROUND(SUM(precipitation_mm), 2) AS total_rain
    FROM elt_weather_hourly
    GROUP BY city
""").fetchdf())


connection.close()
