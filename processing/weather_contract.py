
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class WeatherRecord(BaseModel):

    # Required columns
    city: str = Field(min_length=1)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    humidity_percent: Optional[float] = Field(
        default=None,
        ge=0,
        le=100
    )
    observation_time: datetime

    temperature_c: float = Field(ge=-90, le=60)
    precipitation_mm: Optional[float] = Field(default=None, ge=0)

    ingestion_timestamp: datetime
    source: str = Field(min_length=1)

    class Config:
        extra = "forbid"
