
import duckdb

con = duckdb.connect("data/gold/weather_analytics.duckdb")

# -------------------------
# SCD TYPE 1
# -------------------------

con.execute("""
CREATE OR REPLACE TABLE dim_city_scd1 (
    city_key INTEGER,
    city_name VARCHAR
)
""")

con.execute("""
INSERT INTO dim_city_scd1
VALUES (1, 'Brestt')
""")

print("\n--- SCD TYPE 1: BEFORE ---")
print(con.execute("SELECT * FROM dim_city_scd1").fetchdf())

# Correct the spelling by overwriting the old value
con.execute("""
UPDATE dim_city_scd1
SET city_name = 'Brest'
WHERE city_key = 1
""")

print("\n--- SCD TYPE 1: AFTER ---")
print(con.execute("SELECT * FROM dim_city_scd1").fetchdf())


# -------------------------
# SCD TYPE 2
# -------------------------

con.execute("""
CREATE OR REPLACE TABLE dim_city_scd2 (
    city_key INTEGER,
    city_name VARCHAR,
    valid_from DATE,
    valid_to DATE,
    is_current BOOLEAN
)
""")

con.execute("""
INSERT INTO dim_city_scd2
VALUES (
    1,
    'Brestt',
    DATE '2026-01-01',
    NULL,
    TRUE
)
""")

print("\n--- SCD TYPE 2: BEFORE ---")
print(con.execute("SELECT * FROM dim_city_scd2").fetchdf())

# Close the old version
con.execute("""
UPDATE dim_city_scd2
SET
    valid_to = DATE '2026-12-31',
    is_current = FALSE
WHERE city_key = 1
  AND is_current = TRUE
""")

# Insert the corrected version
con.execute("""
INSERT INTO dim_city_scd2
VALUES (
    2,
    'Brest',
    DATE '2027-01-01',
    NULL,
    TRUE
)
""")

print("\n--- SCD TYPE 2: AFTER ---")
print(con.execute("""
    SELECT *
    FROM dim_city_scd2
    ORDER BY city_key
""").fetchdf())

con.close()
