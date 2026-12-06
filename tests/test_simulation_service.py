from types import SimpleNamespace

import pytest

from app.physics.physics import Projectile, calculate_projectile_motion
from app.schemas.simulation import SimulationUpdate
from app.services import simulation_service


def test_update_simulation_applies_partial_inputs_and_recalculates(monkeypatch):
    existing = SimpleNamespace(
        initial_velocity=20.0,
        angle=45.0,
        y_initial=2.0,
        gravity=9.81,
    )
    updated = {}

    monkeypatch.setattr(
        simulation_service.simulation_repository,
        "get_simulation_by_id",
        lambda db, simulation_id: existing,
    )

    def capture_update(db, simulation_id, data, trajectory_points):
        updated["data"] = data
        updated["trajectory_points"] = trajectory_points
        return "saved simulation"

    monkeypatch.setattr(
        simulation_service.simulation_repository,
        "update_simulation",
        capture_update,
    )

    result = simulation_service.update_simulation(
        None, 7, SimulationUpdate(initial_velocity=30.0)
    )

    assert result == "saved simulation"
    assert updated["data"]["initial_velocity"] == 30.0
    assert updated["data"]["angle"] == 45.0
    assert updated["data"]["y_initial"] == 2.0
    assert updated["data"]["gravity"] == 9.81

    expected_flight_time, expected_max_height, expected_range = (
        calculate_projectile_motion(
            Projectile(
                initial_velocity=30.0,
                angle=45.0,
                y_initial=2.0,
                gravity=9.81,
            )
        )
    )
    assert updated["data"]["flight_time"] == pytest.approx(expected_flight_time)
    assert updated["data"]["max_height"] == pytest.approx(expected_max_height)
    assert updated["data"]["horizontal_range"] == pytest.approx(expected_range)
    assert updated["trajectory_points"][-1]["y"] == 0.0
