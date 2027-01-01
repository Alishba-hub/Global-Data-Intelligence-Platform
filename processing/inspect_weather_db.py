
import duckdb

connection = duckdb.connect(
    "data/gold/weather_analytics.duckdb"
)

print("\n--- TABLES ---")
print(connection.execute("SHOW TABLES").fetchdf())

print("\n--- FIRST 5 WEATHER RECORDS ---")
print(connection.execute("""
    SELECT *
    FROM etl_weather_hourly
    LIMIT 5
""").fetchdf())

print("\n--- WEATHER STATISTICS ---")
print(connection.execute("""
    SELECT
        city,
        COUNT(*) AS total_records,
        AVG(temperature_c) AS avg_temperature,
        MAX(temperature_c) AS max_temperature,
        SUM(precipitation_mm) AS total_rain
    FROM etl_weather_hourly
    GROUP BY city
""").fetchdf())

connection.close()
