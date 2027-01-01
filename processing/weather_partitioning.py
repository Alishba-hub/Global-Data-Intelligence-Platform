
import duckdb

con = duckdb.connect("data/gold/weather_analytics.duckdb")

# Create date-based partitioned Parquet files
con.execute("""
    COPY (
        SELECT
            *,
            YEAR(TRY_CAST(observation_time AS TIMESTAMP)) AS year,
            MONTH(TRY_CAST(observation_time AS TIMESTAMP)) AS month,
            DAY(TRY_CAST(observation_time AS TIMESTAMP)) AS day
        FROM read_parquet(
            'data/silver/weather/weather_silver.parquet'
        )
    )
    TO 'data/silver/weather/partitioned/'
    (
        FORMAT PARQUET,
        PARTITION_BY (year, month, day),
        COMPRESSION ZSTD
    )
""")

print("Partitioned Parquet files created successfully!")

# Read all partitioned files
result = con.execute("""
    SELECT *
    FROM read_parquet(
        'data/silver/weather/partitioned/**/*.parquet',
        hive_partitioning = true
    )
""").fetchdf()

print("\nTotal records:", len(result))
print("\nPartition columns:")
print(result[["year", "month", "day"]].drop_duplicates())

con.close()
