
import duckdb

con = duckdb.connect("data/gold/weather_analytics.duckdb")

result = con.execute("""
    WITH hourly_weather AS (
        SELECT
            c.city_name,
            f.observation_time,
            f.temperature_c,
            f.precipitation_mm
        FROM fact_weather_hourly f
        JOIN dim_city c
            ON f.city_id = c.city_id
    ),

    weather_summary AS (
        SELECT
            city_name,
            COUNT(*) AS total_observations,
            ROUND(AVG(temperature_c), 2) AS avg_temperature,
            ROUND(MAX(temperature_c), 2) AS max_temperature,
            ROUND(SUM(precipitation_mm), 2) AS total_rain
        FROM hourly_weather
        GROUP BY city_name
    )

    SELECT *
    FROM weather_summary
""").fetchdf()

print(result)

con.close()
