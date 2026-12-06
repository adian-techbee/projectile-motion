import pytest

from GUI.gui import calculate_launch_result
from app.physics.physics import Projectile, calculate_projectile_motion
from app.services.weather_service import WindObservation


def test_gui_shared_physics_applies_drag():
    projectile = Projectile(initial_velocity=30, angle=45)

    points, _, _, displacement, _ = calculate_launch_result(
        projectile,
        air_resistance=True,
        mass_kg=0.145,
        diameter_m=0.074,
    )
    ideal_range = calculate_projectile_motion(projectile)[2]

    assert len(points) > 2
    assert displacement < ideal_range


def test_gui_live_wind_adds_eastward_drift():
    projectile = Projectile(initial_velocity=20, angle=45)
    wind = WindObservation(4.0, 270.0)
    flight_time, _, ideal_range = calculate_projectile_motion(projectile)

    points, _, _, displacement, _ = calculate_launch_result(
        projectile,
        wind=wind,
    )

    assert points[-1][1] == pytest.approx(displacement)
    assert displacement == pytest.approx(
        ideal_range + wind.eastward_component_m_s * flight_time
    )
