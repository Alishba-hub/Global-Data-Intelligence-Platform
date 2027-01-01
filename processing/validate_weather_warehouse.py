
import duckdb

con = duckdb.connect("data/gold/weather_analytics.duckdb")

# Check primary key uniqueness
print("\n--- CITY KEY CHECK ---")
print(con.execute("""
    SELECT city_id, COUNT(*) AS occurrences
    FROM dim_city
    GROUP BY city_id
    HAVING COUNT(*) > 1
""").fetchdf())

print("\n--- DATE KEY CHECK ---")
print(con.execute("""
    SELECT date_id, COUNT(*) AS occurrences
    FROM dim_date
    GROUP BY date_id
    HAVING COUNT(*) > 1
""").fetchdf())

# Check foreign key references
print("\n--- INVALID CITY REFERENCES ---")
print(con.execute("""
    SELECT COUNT(*) AS invalid_city_references
    FROM fact_weather_hourly f
    LEFT JOIN dim_city c ON f.city_id = c.city_id
    WHERE c.city_id IS NULL
""").fetchdf())

print("\n--- INVALID DATE REFERENCES ---")
print(con.execute("""
    SELECT COUNT(*) AS invalid_date_references
    FROM fact_weather_hourly f
    LEFT JOIN dim_date d ON f.date_id = d.date_id
    WHERE d.date_id IS NULL
""").fetchdf())

# Check fact grain
print("\n--- DUPLICATE FACT GRAIN CHECK ---")
print(con.execute("""
    SELECT city_id, observation_time, COUNT(*) AS occurrences
    FROM fact_weather_hourly
    GROUP BY city_id, observation_time
    HAVING COUNT(*) > 1
""").fetchdf())

# Query the complete Star Schema
print("\n--- WAREHOUSE ANALYTICS ---")
print(con.execute("""
    SELECT
        c.city_name,
        d.full_date,
        COUNT(*) AS observations,
        ROUND(AVG(f.temperature_c), 2) AS avg_temperature,
        ROUND(MAX(f.temperature_c), 2) AS max_temperature,
        ROUND(SUM(f.precipitation_mm), 2) AS total_precipitation
    FROM fact_weather_hourly f
    JOIN dim_city c ON f.city_id = c.city_id
    JOIN dim_date d ON f.date_id = d.date_id
    GROUP BY c.city_name, d.full_date
""").fetchdf())

con.close()
