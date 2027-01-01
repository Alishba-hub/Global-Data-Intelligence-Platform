
import duckdb

con = duckdb.connect("data/gold/weather_analytics.duckdb")

print("\n--- SOURCE DATA ---")

print(con.execute("""
    SELECT
        COUNT(*) AS total_records,
        COUNT(DISTINCT observation_time) AS unique_timestamps,
        MIN(observation_time) AS first_observation,
        MAX(observation_time) AS last_observation
    FROM elt_weather_hourly
""").fetchdf())

print("\n--- WAREHOUSE DATA ---")

print(con.execute("""
    SELECT
        COUNT(*) AS total_records,
        COUNT(DISTINCT observation_time) AS unique_timestamps,
        MIN(observation_time) AS first_observation,
        MAX(observation_time) AS last_observation
    FROM fact_weather_hourly
""").fetchdf())

print("\n--- NEW RECORDS NOT YET LOADED ---")

print(con.execute("""
    SELECT COUNT(*) AS pending_records
    FROM elt_weather_hourly w
    WHERE NOT EXISTS (
        SELECT 1
        FROM fact_weather_hourly f
        JOIN dim_city c ON f.city_id = c.city_id
        WHERE c.city_name = w.city
          AND f.observation_time = w.observation_time
    )
""").fetchdf())

con.close()
