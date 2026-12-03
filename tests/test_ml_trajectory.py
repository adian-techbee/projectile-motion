import math

import pytest

from app.main import app
from app.ml.trajectory_model import get_trained_model
from app.physics.physics import Projectile, calculate_projectile_motion, velocity_components


def test_model_generalizes_to_unseen_trajectory():
    model, accuracy = get_trained_model()
    projectile = Projectile(
        initial_velocity=37.5,
        angle=42.0,
        y_initial=3.0,
        gravity=9.81,
    )
    trajectory = model.predict_trajectory(projectile, steps=21)
    flight_time, _, horizontal_range = calculate_projectile_motion(projectile)
    vx, vy = velocity_components(projectile)

    assert len(trajectory) == 21
    assert trajectory[0] == pytest.approx((0.0, 0.0, projectile.y_initial))
    assert trajectory[-1][0] == pytest.approx(flight_time)
    assert trajectory[-1][1] == pytest.approx(horizontal_range, abs=1e-8)
    for time, x, y in trajectory:
        expected_y = max(
            0.0,
            projectile.y_initial + vy * time - 0.5 * projectile.gravity * time**2,
        )
        assert x == pytest.approx(vx * time, abs=1e-8)
        assert y == pytest.approx(expected_y, abs=1e-8)

    assert math.isfinite(accuracy.rmse_m)
    assert accuracy.rmse_m < 1e-8
    assert accuracy.test_samples > 0


def test_prediction_rejects_invalid_time_and_step_count():
    model, _ = get_trained_model()
    projectile = Projectile(initial_velocity=10, angle=45)

    with pytest.raises(ValueError, match="Time must"):
        model.predict(projectile, -1)
    with pytest.raises(ValueError, match="at least two steps"):
        model.predict_trajectory(projectile, steps=1)


def test_prediction_and_evaluation_api():
    from fastapi.testclient import TestClient

    client = TestClient(app)
    prediction = client.post(
        "/projectile_motion",
        json={"initial_velocity": 20, "angle": 45},
    )
    evaluation = client.get("/projectile_motion/evaluate")

    assert prediction.status_code == 200
    assert len(prediction.json()["trajectory"]) == 101
    assert prediction.json()["accuracy"]["rmse_m"] < 1e-8
    assert evaluation.status_code == 200
    assert evaluation.json()["test_samples"] > 0
    assert client.post(
        "/projectile_motion",
        json={"initial_velocity": 20, "angle": 45, "gravity": 0},
    ).status_code == 422
