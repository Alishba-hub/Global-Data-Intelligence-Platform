
import duckdb

DB_PATH = "data/gold/weather_analytics.duckdb"

con = duckdb.connect(DB_PATH)

# 1. Create City Dimension
con.execute("""
CREATE OR REPLACE TABLE dim_city AS
SELECT
    ROW_NUMBER() OVER (ORDER BY city) AS city_id,
    city AS city_name,
    'France' AS country,
    latitude,
    longitude
FROM (
    SELECT DISTINCT city, latitude, longitude
    FROM elt_weather_hourly
);
""")

# 2. Create Date Dimension
con.execute("""
CREATE OR REPLACE TABLE dim_date AS
SELECT
    ROW_NUMBER() OVER (ORDER BY observation_date) AS date_id,
    observation_date AS full_date,
    DAY(observation_date) AS day,
    MONTH(observation_date) AS month,
    YEAR(observation_date) AS year
FROM (
    SELECT DISTINCT CAST(observation_time AS DATE) AS observation_date
    FROM elt_weather_hourly
);
""")

# 3. Create Hourly Weather Fact Table
con.execute("""
CREATE OR REPLACE TABLE fact_weather_hourly AS
SELECT
    c.city_id,
    d.date_id,
    w.observation_time,
    w.temperature_c,
    w.precipitation_mm
FROM elt_weather_hourly w
JOIN dim_city c
    ON w.city = c.city_name
JOIN dim_date d
    ON CAST(w.observation_time AS DATE) = d.full_date;
""")

# 4. Inspect results
for table in ["dim_city", "dim_date", "fact_weather_hourly"]:
    print(f"\n--- {table} ---")
    print(con.execute(f"SELECT * FROM {table}").fetchdf())

con.close()

print("\nWeather warehouse created successfully!")
