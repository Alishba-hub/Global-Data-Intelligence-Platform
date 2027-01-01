
import json
from pathlib import Path

from pydantic import ValidationError
from weather_contract import WeatherRecord


BASE_DIR = Path(__file__).resolve().parents[1]

SILVER_FILE = (
    BASE_DIR
    / "data"
    / "silver"
    / "weather"
    / "weather_silver.json"
)


def validate_weather_data():

    with open(SILVER_FILE, "r", encoding="utf-8") as file:
        records = json.load(file)

    valid_records = []
    invalid_records = []

    for index, record in enumerate(records):

        try:
            validated_record = WeatherRecord(**record)
            valid_records.append(validated_record)

        except ValidationError as error:
            invalid_records.append({
                "record_number": index + 1,
                "errors": error.errors()
            })

    print("DATA CONTRACT VALIDATION")
    print("------------------------")
    print(f"Total records: {len(records)}")
    print(f"Valid records: {len(valid_records)}")
    print(f"Invalid records: {len(invalid_records)}")

    if invalid_records:
        print("\nValidation errors:")

        for item in invalid_records:
            print(f"\nRecord {item['record_number']}")

            for error in item["errors"]:
                print(error["loc"], "-", error["msg"])

    else:
        print("\nAll records satisfy the data contract!")


if __name__ == "__main__":
    validate_weather_data()
