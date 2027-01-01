
import duckdb

con = duckdb.connect("data/gold/weather_analytics.duckdb")

print("\n--- INNER JOIN ---")
print(con.execute("""
    SELECT c.city_name, COUNT(*) AS observations
    FROM fact_weather_hourly f
    INNER JOIN dim_city c
        ON f.city_id = c.city_id
    GROUP BY c.city_name
""").fetchdf())

print("\n--- LEFT JOIN ---")
print(con.execute("""
    SELECT c.city_name, COUNT(f.city_id) AS observations
    FROM dim_city c
    LEFT JOIN fact_weather_hourly f
        ON c.city_id = f.city_id
    GROUP BY c.city_name
""").fetchdf())

print("\n--- FULL OUTER JOIN ---")
print(con.execute("""
    SELECT c.city_name, f.observation_time
    FROM dim_city c
    FULL OUTER JOIN fact_weather_hourly f
        ON c.city_id = f.city_id
""").fetchdf())

con.close()
