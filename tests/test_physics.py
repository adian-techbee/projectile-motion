import pytest

from app.physics.physics import (
    Projectile,
    calculate_projectile_motion,
    generate_trajectory,
)


def test_trajectory_lands_at_calculated_range():
    projectile = Projectile(initial_velocity=20, angle=45)
    _, _, expected_range = calculate_projectile_motion(projectile)

    final_time, final_x, final_y = list(generate_trajectory(projectile, dt=0.25))[-1]

    assert final_time > 0
    assert final_x == pytest.approx(expected_range)
    assert final_y == 0