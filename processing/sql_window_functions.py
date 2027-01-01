
import duckdb

con = duckdb.connect("data/gold/weather_analytics.duckdb")

# 1. Rank weather observations by temperature
print("\n--- TEMPERATURE RANKING ---")

result = con.execute("""
    SELECT
        city,
        observation_time,
        temperature_c,
        ROW_NUMBER() OVER (
            PARTITION BY city
            ORDER BY temperature_c DESC
        ) AS temperature_rank
    FROM elt_weather_hourly
    ORDER BY temperature_rank
""").fetchdf()

print(result)


# 2. Compare current temperature with previous hour
print("\n--- HOURLY TEMPERATURE CHANGE ---")

result = con.execute("""
    SELECT
        city,
        observation_time,
        temperature_c,

        LAG(temperature_c) OVER (
            PARTITION BY city
            ORDER BY observation_time
        ) AS previous_temperature,

        temperature_c -
        LAG(temperature_c) OVER (
            PARTITION BY city
            ORDER BY observation_time
        ) AS temperature_change

    FROM elt_weather_hourly
    ORDER BY observation_time
""").fetchdf()

print(result)

con.close()
