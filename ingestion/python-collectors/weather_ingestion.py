
import json
from datetime import datetime, timezone
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


API_URL = "https://api.open-meteo.com/v1/forecast"

CITY = "Brest"
LATITUDE = 48.3904
LONGITUDE = -4.4861

PARAMETERS = {
    "latitude": LATITUDE,
    "longitude": LONGITUDE,
    "current": [
        "temperature_2m",
        "relative_humidity_2m",
        "wind_speed_10m",
    ],
    "hourly": [
        "temperature_2m",
        "precipitation",
    ],
    "timezone": "Europe/Paris",
    "forecast_days": 1,
}


def create_session():

    retry_strategy = Retry(
        total=3,
        connect=3,
        read=3,
        status=3,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
        respect_retry_after_header=True,
    )

    adapter = HTTPAdapter(max_retries=retry_strategy)

    session = requests.Session()
    session.mount("https://", adapter)

    return session


def fetch_weather_data():

    session = create_session()

    response = session.get(
        API_URL,
        params=PARAMETERS,
        timeout=(5, 30),
    )

    response.raise_for_status()

    return response.json()


def save_to_bronze(raw_data):

    ingestion_time = datetime.now(timezone.utc)

    output_dir = Path("data/bronze/weather")
    output_dir.mkdir(parents=True, exist_ok=True)

    filename = (
        f"brest_weather_"
        f"{ingestion_time.strftime('%Y%m%dT%H%M%SZ')}.json"
    )

    output_path = output_dir / filename

    bronze_record = {
        "city": CITY,
        "ingestion_timestamp": ingestion_time.isoformat(),
        "source": "open-meteo",
        "raw_response": raw_data,
    }

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(bronze_record, file, indent=4)

    print(f"Weather data saved: {output_path}")


def main():

    try:
        print(f"Fetching weather data for {CITY}...")

        raw_data = fetch_weather_data()

        save_to_bronze(raw_data)

        print("Ingestion completed successfully!")

    except requests.RequestException as error:
        print(f"API request failed after retries: {error}")


if __name__ == "__main__":
    main()
