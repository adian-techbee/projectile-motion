import math
from dataclasses import dataclass

import httpx


OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


class WeatherServiceError(Exception):
    """Raised when Open-Meteo cannot provide usable weather data."""


@dataclass(frozen=True)
class WindObservation:
    speed_m_s: float
    direction_degrees: float

    @property
    def eastward_component_m_s(self) -> float:
        """Return the wind's east-west component (positive values point east)."""
        return -self.speed_m_s * math.sin(math.radians(self.direction_degrees))


def get_current_wind(latitude: float, longitude: float) -> WindObservation:
    """Fetch the current wind speed and direction for a coordinate."""
    if not math.isfinite(latitude) or not -90 <= latitude <= 90:
        raise ValueError("latitude must be between -90 and 90")
    if not math.isfinite(longitude) or not -180 <= longitude <= 180:
        raise ValueError("longitude must be between -180 and 180")

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "wind_speed_10m,wind_direction_10m",
        "wind_speed_unit": "ms",
    }

    try:
        response = httpx.get(OPEN_METEO_URL, params=params, timeout=10.0)
        response.raise_for_status()
        current = response.json()["current"]
        speed = float(current["wind_speed_10m"])
        direction = float(current["wind_direction_10m"])
    except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
        raise WeatherServiceError(
            "Could not retrieve valid current wind data from Open-Meteo"
        ) from exc

    if not math.isfinite(speed) or speed < 0:
        raise WeatherServiceError("Open-Meteo returned an invalid wind speed")
    if not math.isfinite(direction) or not 0 <= direction <= 360:
        raise WeatherServiceError("Open-Meteo returned an invalid wind direction")

    return WindObservation(speed_m_s=speed, direction_degrees=direction)
