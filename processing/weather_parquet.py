
import duckdb

con = duckdb.connect("data/gold/weather_analytics.duckdb")

# Read cleaned Silver JSON
con.execute("""
    COPY (
        SELECT *
        FROM read_json_auto(
            'data/silver/weather/weather_silver.json'
        )
    )
    TO 'data/silver/weather/weather_silver.parquet'
    (FORMAT PARQUET, COMPRESSION ZSTD)
""")

print("Silver JSON converted to Parquet!")

# Read Parquet and inspect records
result = con.execute("""
    SELECT *
    FROM read_parquet(
        'data/silver/weather/weather_silver.parquet'
    )
    LIMIT 5
""").fetchdf()

print("\n--- PARQUET DATA ---")
print(result)

# Count records
count = con.execute("""
    SELECT COUNT(*)
    FROM read_parquet(
        'data/silver/weather/weather_silver.parquet'
    )
""").fetchone()[0]

print("\nTotal Parquet records:", count)

con.close()
