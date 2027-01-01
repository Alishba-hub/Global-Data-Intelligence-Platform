
import duckdb

con = duckdb.connect()

query = """
SELECT
    city,
    observation_time,
    temperature_c
FROM read_parquet(
    'data/silver/weather/partitioned/**/*.parquet',
    hive_partitioning = true
)
WHERE year = 2026
  AND month = 12
  AND day = 31
"""

print("--- FILTERED WEATHER DATA ---")
print(con.execute(query).fetchdf())

print("\n--- QUERY EXECUTION PLAN ---")
print(con.execute("EXPLAIN " + query).fetchall())

con.close()
