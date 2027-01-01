
import duckdb

DB_PATH = "data/gold/weather_analytics.duckdb"

con = duckdb.connect(DB_PATH)

# Record existing row counts
before = con.execute("""
    SELECT COUNT(*) FROM fact_weather_hourly
""").fetchone()[0]

print("Existing fact records:", before)

# 1. Insert new cities only
con.execute("""
    INSERT INTO dim_city
    SELECT
        COALESCE((SELECT MAX(city_id) FROM dim_city), 0)
        + ROW_NUMBER() OVER (ORDER BY city) AS city_id,
        city,
        'France',
        latitude,
        longitude
    FROM (
        SELECT DISTINCT w.city, w.latitude, w.longitude
        FROM elt_weather_hourly w
        WHERE NOT EXISTS (
            SELECT 1
            FROM dim_city c
            WHERE c.city_name = w.city
        )
    ) new_cities
""")

# 2. Insert new dates only
con.execute("""
    INSERT INTO dim_date
    SELECT
        COALESCE((SELECT MAX(date_id) FROM dim_date), 0)
        + ROW_NUMBER() OVER (ORDER BY observation_date) AS date_id,
        observation_date,
        DAY(observation_date),
        MONTH(observation_date),
        YEAR(observation_date)
    FROM (
        SELECT DISTINCT CAST(observation_time AS DATE) AS observation_date
        FROM elt_weather_hourly
        WHERE NOT EXISTS (
            SELECT 1
            FROM dim_date d
            WHERE d.full_date = CAST(observation_time AS DATE)
        )
    ) new_dates
""")

# 3. Insert only new weather observations
con.execute("""
    INSERT INTO fact_weather_hourly
    SELECT
        c.city_id,
        d.date_id,
        w.observation_time,
        w.temperature_c,
        w.precipitation_mm
    FROM elt_weather_hourly w
    JOIN dim_city c ON w.city = c.city_name
    JOIN dim_date d
        ON CAST(w.observation_time AS DATE) = d.full_date
    WHERE NOT EXISTS (
        SELECT 1
        FROM fact_weather_hourly f
        WHERE f.city_id = c.city_id
          AND f.observation_time = w.observation_time
    )
""")

after = con.execute("""
    SELECT COUNT(*) FROM fact_weather_hourly
""").fetchone()[0]

print("Fact records after load:", after)
print("New records inserted:", after - before)

con.close()

print("Incremental load completed!")
