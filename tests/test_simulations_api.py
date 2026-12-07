import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.weather_service import WeatherServiceError, WindObservation


def test_create_simulation_rejects_zero_gravity():
    client = TestClient(app)
    response = client.post(
        "/simulations/",
        json={"initial_velocity": 20, "angle": 45, "gravity": 0},
    )

    assert response.status_code == 422


def test_projectile_prediction_rejects_non_finite_angle():
    client = TestClient(app)

    response = client.post(
        "/projectile_motion",
        json={"initial_velocity": 20, "angle": "Infinity"},
    )

    assert response.status_code == 422


def test_projectile_prediction_returns_ideal_trajectory():
    client = TestClient(app)

    response = client.post(
        "/projectile_motion",
        json={"initial_velocity": 20, "angle": 45},
    )

    assert response.status_code == 200
    result = response.json()
    assert len(result["trajectory"]) == 101
    assert result["trajectory"][0] == {"time": 0.0, "x": 0.0, "y": 0.0}
    assert result["trajectory"][-1]["y"] == 0.0
    assert "accuracy" not in result
    assert "Ideal projectile motion" in result["physics_basis"]


def test_weather_prediction_uses_wind_and_reports_displacement(monkeypatch):
    monkeypatch.setattr(
        "app.main.get_current_wind",
        lambda latitude, longitude: WindObservation(4.0, 270.0),
    )
    client = TestClient(app)

    response = client.post(
        "/projectile_motion/weather",
        json={
            "initial_velocity": 20,
            "angle": 45,
            "latitude": 47.6,
            "longitude": -122.3,
        },
    )

    assert response.status_code == 200
    result = response.json()
    assert result["wind"]["eastward_component_m_s"] == pytest.approx(4.0)
    assert result["wind_drift_m"] > 0
    assert result["horizontal_displacement_m"] == pytest.approx(
        result["ideal_horizontal_range_m"] + result["wind_drift_m"]
    )
    assert result["trajectory"][-1]["x"] == pytest.approx(
        result["horizontal_displacement_m"]
    )


def test_weather_prediction_rejects_out_of_range_coordinates():
    client = TestClient(app)

    response = client.post(
        "/projectile_motion/weather",
        json={
            "initial_velocity": 20,
            "angle": 45,
            "latitude": 91,
            "longitude": 0,
        },
    )

    assert response.status_code == 422


def test_weather_prediction_reports_provider_failure_as_502(monkeypatch):
    def unavailable(latitude, longitude):
        raise WeatherServiceError("provider unavailable")

    monkeypatch.setattr("app.main.get_current_wind", unavailable)
    client = TestClient(app)

    response = client.post(
        "/projectile_motion/weather",
        json={
            "initial_velocity": 20,
            "angle": 45,
            "latitude": 47.6,
            "longitude": -122.3,
        },
    )

    assert response.status_code == 502
    assert response.json()["detail"] == "Weather data is temporarily unavailable."


def test_realistic_prediction_uses_drag_and_optional_wind(monkeypatch):
    monkeypatch.setattr(
        "app.main.get_current_wind",
        lambda latitude, longitude: WindObservation(4.0, 270.0),
    )
    client = TestClient(app)

    response = client.post(
        "/projectile_motion/realistic",
        json={
            "initial_velocity": 30,
            "angle": 45,
            "mass_kg": 0.145,
            "diameter_m": 0.074,
            "latitude": 47.6,
            "longitude": -122.3,
        },
    )

    assert response.status_code == 200
    result = response.json()
    assert result["air_resistance"]["mass_kg"] == pytest.approx(0.145)
    assert result["wind"]["eastward_component_m_s"] == pytest.approx(4.0)
    assert result["trajectory"][-1]["x"] == pytest.approx(
        result["horizontal_displacement_m"]
    )
    assert result["impact_speed_m_s"] > 0


def test_realistic_prediction_without_coordinates_does_not_fetch_weather(monkeypatch):
    def unexpected_weather_request(*args, **kwargs):
        pytest.fail("Weather should not be requested when coordinates are omitted")

    monkeypatch.setattr("app.main.get_current_wind", unexpected_weather_request)
    client = TestClient(app)

    response = client.post(
        "/projectile_motion/realistic",
        json={
            "initial_velocity": 30,
            "angle": 45,
            "mass_kg": 0.145,
            "diameter_m": 0.074,
        },
    )

    assert response.status_code == 200
    assert response.json()["wind"] is None


def test_realistic_prediction_requires_both_coordinates():
    client = TestClient(app)

    response = client.post(
        "/projectile_motion/realistic",
        json={
            "initial_velocity": 30,
            "angle": 45,
            "mass_kg": 0.145,
            "diameter_m": 0.074,
            "latitude": 47.6,
        },
    )

    assert response.status_code == 422


def test_realistic_prediction_returns_502_when_weather_fails(monkeypatch):
    def unavailable(latitude, longitude):
        raise WeatherServiceError("provider unavailable")

    monkeypatch.setattr("app.main.get_current_wind", unavailable)
    client = TestClient(app)

    response = client.post(
        "/projectile_motion/realistic",
        json={
            "initial_velocity": 30,
            "angle": 45,
            "mass_kg": 0.145,
            "diameter_m": 0.074,
            "latitude": 47.6,
            "longitude": -122.3,
        },
    )

    assert response.status_code == 502

def test_target_prediction_returns_solutions():
    client = TestClient(app)

    response = client.post(
        "/projectile_motion/target",
        json={"initial_velocity": 20, "target_distance": 35},
    )

    assert response.status_code == 200
    result = response.json()
    assert result["reachable"] is True
    assert len(result["solutions"]) == 2
    assert result["solutions"][0]["angle_degrees"] < result["solutions"][1]["angle_degrees"]
    assert result["solutions"][0]["trajectory"][-1]["x"] == pytest.approx(35)


def test_target_prediction_reports_unreachable_target():
    client = TestClient(app)

    response = client.post(
        "/projectile_motion/target",
        json={"initial_velocity": 20, "target_distance": 45},
    )

    assert response.status_code == 200
    assert response.json() == {
        "reachable": False,
        "solutions": [],
        "model": "Ideal projectile motion without air resistance or wind.",
    }


def test_target_prediction_rejects_invalid_inputs():
    client = TestClient(app)

    response = client.post(
        "/projectile_motion/target",
        json={"initial_velocity": 0, "target_distance": 35},
    )

    assert response.status_code == 422