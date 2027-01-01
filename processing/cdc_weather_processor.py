
import json
from pathlib import Path

import duckdb


EVENT_FILE = Path("processing/cdc_weather_events.json")
DB_FILE = Path("data/gold/weather_analytics.duckdb")

SIMULATE_FAILURE = False
FAIL_EVENT_ID = "event-005"

STREAM_NAME = "weather_events"


def main():
    print("Starting CDC simulation...")

    events = json.loads(EVENT_FILE.read_text(encoding="utf-8"))
    connection = duckdb.connect(str(DB_FILE))

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS cdc_weather (
                city VARCHAR,
                observation_time TIMESTAMP,
                temperature_c DOUBLE
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS processed_cdc_events (
                event_id VARCHAR PRIMARY KEY
            )
        """)

        # Store consumer progress
        connection.execute("""
            CREATE TABLE IF NOT EXISTS cdc_checkpoints (
                stream_name VARCHAR PRIMARY KEY,
                next_offset INTEGER
            )
        """)

        connection.execute("""
            INSERT INTO cdc_checkpoints
            VALUES (?, 0)
            ON CONFLICT (stream_name) DO NOTHING
        """, [STREAM_NAME])

        for offset, event in enumerate(events):

            event_id = event["event_id"]
            operation = event["op"]

            # Read the saved checkpoint
            next_offset = connection.execute("""
                SELECT next_offset
                FROM cdc_checkpoints
                WHERE stream_name = ?
            """, [STREAM_NAME]).fetchone()[0]

            # Resume from the saved position
            if offset < next_offset:
                print(f"Skipping already checkpointed offset: {offset}")
                continue

            already_processed = connection.execute("""
                SELECT COUNT(*)
                FROM processed_cdc_events
                WHERE event_id = ?
            """, [event_id]).fetchone()[0]

            # Handle events processed before checkpointing was added
            if already_processed:
                connection.execute("BEGIN TRANSACTION")
                try:
                    connection.execute("""
                        UPDATE cdc_checkpoints
                        SET next_offset = ?
                        WHERE stream_name = ?
                    """, [offset + 1, STREAM_NAME])

                    connection.execute("COMMIT")
                    print(f"Skipping duplicate event: {event_id}")

                except Exception:
                    connection.execute("ROLLBACK")
                    raise

                continue

            connection.execute("BEGIN TRANSACTION")

            try:
                if operation in ("c", "u"):

                    connection.execute("""
                        DELETE FROM cdc_weather
                        WHERE city = ?
                        AND observation_time = ?
                    """, [
                        event["city"],
                        event["observation_time"]
                    ])

                    connection.execute("""
                        INSERT INTO cdc_weather
                        VALUES (?, ?, ?)
                    """, [
                        event["city"],
                        event["observation_time"],
                        event["temperature_c"]
                    ])

                elif operation == "d":

                    connection.execute("""
                        DELETE FROM cdc_weather
                        WHERE city = ?
                        AND observation_time = ?
                    """, [
                        event["city"],
                        event["observation_time"]
                    ])

                else:
                    raise ValueError(f"Unknown operation: {operation}")

                if SIMULATE_FAILURE and event_id == FAIL_EVENT_ID:
                    raise RuntimeError(
                        "Simulated crash before event acknowledgement"
                    )

                # Save event ID and checkpoint atomically
                connection.execute("""
                    INSERT INTO processed_cdc_events
                    VALUES (?)
                """, [event_id])

                connection.execute("""
                    UPDATE cdc_checkpoints
                    SET next_offset = ?
                    WHERE stream_name = ?
                """, [offset + 1, STREAM_NAME])

                connection.execute("COMMIT")

                print(
                    f"Processed {operation}: {event_id} "
                    f"(offset {offset})"
                )

            except Exception:
                connection.execute("ROLLBACK")
                print(f"Rolled back event: {event_id}")
                raise

        print("\n--- FINAL CDC TABLE ---")
        print(connection.execute("""
            SELECT *
            FROM cdc_weather
            ORDER BY city
        """).fetchdf())

        print("\n--- PROCESSED EVENTS ---")
        print(connection.execute("""
            SELECT *
            FROM processed_cdc_events
            ORDER BY event_id
        """).fetchdf())

        print("\n--- CDC CHECKPOINT ---")
        print(connection.execute("""
            SELECT *
            FROM cdc_checkpoints
        """).fetchdf())

    finally:
        connection.close()

    print("\nCDC simulation completed!")


if __name__ == "__main__":
    main()
