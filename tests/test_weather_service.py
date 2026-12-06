from unittest.mock import MagicMock

import httpx
import pytest

from app.services import weather_service
from app.services.weather_service import (
    WeatherServiceError,
    WindObservation,
    get_current_wind,
)


def test_get_current_wind_requests_meters_per_second(monkeypatch):
    response = MagicMock()
    response.json.return_value = {
        "current": {
            "wind_speed_10m": 3.5,
            "wind_direction_10m": 270,
        }
    }
    calls = {}

    def fake_get(url, *, params, timeout):
        calls.update(url=url, params=params, timeout=timeout)
        return response

    monkeypatch.setattr(weather_service.httpx, "get", fake_get)

    result = get_current_wind(47.6, -122.3)

    assert result == WindObservation(3.5, 270.0)
    assert result.eastward_component_m_s == pytest.approx(3.5)
    assert calls["url"] == weather_service.OPEN_METEO_URL
    assert calls["params"]["wind_speed_unit"] == "ms"
    assert calls["params"]["current"] == "wind_speed_10m,wind_direction_10m"
    assert calls["timeout"] == 10.0
    response.raise_for_status.assert_called_once_with()


@pytest.mark.parametrize(
    ("latitude", "longitude"),
    [(90.1, 0), (-90.1, 0), (0, 180.1), (0, -180.1), (float("nan"), 0)],
)
def test_get_current_wind_rejects_invalid_coordinates(
    monkeypatch, latitude, longitude
):
    def unexpected_request(*args, **kwargs):
        pytest.fail("The weather API should not be called for invalid coordinates")

    monkeypatch.setattr(weather_service.httpx, "get", unexpected_request)

    with pytest.raises(ValueError):
        get_current_wind(latitude, longitude)


def test_get_current_wind_wraps_provider_errors(monkeypatch):
    def provider_timeout(*args, **kwargs):
        request = httpx.Request("GET", weather_service.OPEN_METEO_URL)
        raise httpx.TimeoutException("request timed out", request=request)

    monkeypatch.setattr(weather_service.httpx, "get", provider_timeout)

    with pytest.raises(WeatherServiceError, match="Open-Meteo"):
        get_current_wind(47.6, -122.3)


def test_get_current_wind_rejects_invalid_provider_data(monkeypatch):
    response = MagicMock()
    response.json.return_value = {
        "current": {
            "wind_speed_10m": -1,
            "wind_direction_10m": 270,
        }
    }
    monkeypatch.setattr(weather_service.httpx, "get", lambda *args, **kwargs: response)

    with pytest.raises(WeatherServiceError, match="invalid wind speed"):
        get_current_wind(47.6, -122.3)