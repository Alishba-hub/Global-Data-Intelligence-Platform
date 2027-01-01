
from processing.weather_silver import transform_weather_data


def test_silver_pipeline_deduplicates_records():

    # Run the actual Silver pipeline
    transform_weather_data()

    import json
    from pathlib import Path

    output_file = Path("data/silver/weather/weather_silver.json")

    with output_file.open("r", encoding="utf-8") as file:
        records = json.load(file)

    # Every city + timestamp + source combination must be unique
    keys = [
        (
            record["city"],
            record["observation_time"],
            record["source"]
        )
        for record in records
    ]

    assert len(keys) == len(set(keys))


def test_silver_pipeline_is_idempotent():

    import json
    from pathlib import Path

    output_file = Path("data/silver/weather/weather_silver.json")

    # First execution
    transform_weather_data()

    with output_file.open("r", encoding="utf-8") as file:
        first_result = json.load(file)

    # Second execution
    transform_weather_data()

    with output_file.open("r", encoding="utf-8") as file:
        second_result = json.load(file)

    assert first_result == second_result

