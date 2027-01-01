
import json
import math
from datetime import datetime
from pathlib import Path

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SILVER_DIR = PROJECT_ROOT / "data" / "silver" / "weather"


def load_silver_records():
    files = sorted(SILVER_DIR.glob("*_silver.json"))

    if not files:
        raise FileNotFoundError("No Silver weather files found.")

    with files[-1].open("r", encoding="utf-8") as file:
        return json.load(file)


@pytest.fixture
def records():
    return load_silver_records()


def test_silver_data_is_not_empty(records):
    assert len(records) > 0


def test_required_fields_exist(records):
    required_fields = {
        "city",
        "latitude",
        "longitude",
        "observation_time",
        "temperature_c",
        "precipitation_mm",
        "ingestion_timestamp",
        "source",
    }

    for record in records:
        assert required_fields.issubset(record.keys())


def test_city_and_source_are_present(records):
    for record in records:
        assert record["city"]
        assert record["source"]


def test_temperature_is_valid(records):
    for record in records:
        temperature = record["temperature_c"]

        if temperature is not None:
            assert isinstance(temperature, (int, float))
            assert math.isfinite(temperature)
            assert -90 <= temperature <= 60


def test_precipitation_is_valid(records):
    for record in records:
        rain = record["precipitation_mm"]

        if rain is not None:
            assert isinstance(rain, (int, float))
            assert math.isfinite(rain)
            assert rain >= 0


def test_observation_timestamps_are_valid(records):
    for record in records:
        datetime.fromisoformat(record["observation_time"])


def test_ingestion_timestamps_are_timezone_aware(records):
    for record in records:
        timestamp = datetime.fromisoformat(
            record["ingestion_timestamp"]
        )

        assert timestamp.tzinfo is not None
        assert timestamp.utcoffset() is not None


def test_no_duplicate_city_observation_pairs(records):
    keys = [
        (record["city"], record["observation_time"])
        for record in records
    ]

    assert len(keys) == len(set(keys))
