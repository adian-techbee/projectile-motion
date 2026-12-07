import pytest

from app.physics.physics import (
    Projectile,
    angle_solver,
    calculate_projectile_motion,
    generate_trajectory,
    simulate_with_air_resistance,
)


def test_trajectory_lands_at_calculated_range():
    projectile = Projectile(initial_velocity=20, angle=45)
    _, _, expected_range = calculate_projectile_motion(projectile)

    final_time, final_x, final_y = list(generate_trajectory(projectile, dt=0.25))[-1]

    assert final_time > 0
    assert final_x == pytest.approx(expected_range)
    assert final_y == 0


@pytest.mark.parametrize("dt", [0, -0.1, float("inf"), float("nan")])
def test_trajectory_rejects_invalid_time_step(dt):
    projectile = Projectile(initial_velocity=20, angle=45)

    with pytest.raises(ValueError, match="Time step dt"):
        list(generate_trajectory(projectile, dt=dt))


@pytest.mark.parametrize(
    "invalid_input",
    [
        {"initial_velocity": -1},
        {"initial_velocity": float("nan")},
        {"angle": float("inf")},
        {"y_initial": float("nan")},
        {"gravity": float("inf")},
    ],
)
def test_projectile_rejects_invalid_inputs(invalid_input):
    projectile_input = {
        "initial_velocity": 20,
        "angle": 45,
        "y_initial": 0,
        "gravity": 9.81,
    }
    projectile_input.update(invalid_input)

    with pytest.raises(ValueError):
        Projectile(**projectile_input)


def test_zero_drag_matches_ideal_projectile_motion():
    projectile = Projectile(initial_velocity=25, angle=45, y_initial=2)
    result = simulate_with_air_resistance(
        projectile,
        mass_kg=1,
        diameter_m=0.1,
        drag_coefficient=0,
    )
    ideal_flight_time, ideal_max_height, ideal_range = calculate_projectile_motion(
        projectile
    )

    assert result.flight_time_s == pytest.approx(ideal_flight_time, abs=0.002)
    assert result.max_height_m == pytest.approx(ideal_max_height, abs=0.002)
    assert result.horizontal_displacement_m == pytest.approx(ideal_range, abs=0.01)


def test_air_resistance_reduces_range_and_height():
    projectile = Projectile(initial_velocity=30, angle=45)
    ideal_flight_time, ideal_max_height, ideal_range = calculate_projectile_motion(
        projectile
    )

    result = simulate_with_air_resistance(
        projectile,
        mass_kg=0.145,
        diameter_m=0.074,
    )

    assert result.horizontal_displacement_m < ideal_range
    assert result.max_height_m < ideal_max_height
    assert result.impact_speed_m_s > 0
    assert result.flight_time_s > 0


def test_eastward_wind_changes_drag_trajectory():
    projectile = Projectile(initial_velocity=30, angle=45)
    no_wind = simulate_with_air_resistance(
        projectile, mass_kg=0.145, diameter_m=0.074
    )
    tailwind = simulate_with_air_resistance(
        projectile,
        mass_kg=0.145,
        diameter_m=0.074,
        wind_east_m_s=8,
    )

    assert tailwind.horizontal_displacement_m > no_wind.horizontal_displacement_m


@pytest.mark.parametrize(
    ("parameter", "value"),
    [
        ("mass_kg", 0),
        ("diameter_m", -1),
        ("drag_coefficient", -0.1),
        ("air_density_kg_m3", float("nan")),
        ("wind_east_m_s", float("inf")),
    ],
)
def test_air_resistance_rejects_invalid_parameters(parameter, value):
    projectile = Projectile(initial_velocity=20, angle=45)
    arguments = {"mass_kg": 1, "diameter_m": 0.1}
    arguments[parameter] = value

    with pytest.raises(ValueError):
        simulate_with_air_resistance(projectile, **arguments)

def test_angle_solver_returns_two_angles_for_reachable_target():
    angles = angle_solver(initial_velocity=20, target_distance=35)

    assert len(angles) == 2
    assert angles == sorted(angles)
    for angle in angles:
        projectile = Projectile(initial_velocity=20, angle=angle)
        assert calculate_projectile_motion(projectile)[2] == pytest.approx(35)


def test_angle_solver_returns_one_angle_at_maximum_range():
    maximum_range = 20**2 / 9.81

    angles = angle_solver(initial_velocity=20, target_distance=maximum_range)

    assert angles == pytest.approx([45])


def test_angle_solver_returns_no_angles_for_unreachable_target():
    assert angle_solver(initial_velocity=20, target_distance=45) == []


def test_angle_solver_handles_nonzero_launch_height():
    angles = angle_solver(initial_velocity=20, target_distance=40, y_initial=10)

    assert angles
    for angle in angles:
        projectile = Projectile(
            initial_velocity=20,
            angle=angle,
            y_initial=10,
        )
        assert calculate_projectile_motion(projectile)[2] == pytest.approx(40)


@pytest.mark.parametrize(
    ("initial_velocity", "target_distance", "y_initial", "gravity"),
    [
        (0, 10, 0, 9.81),
        (20, 0, 0, 9.81),
        (20, 10, -1, 9.81),
        (20, 10, 0, 0),
        (float("nan"), 10, 0, 9.81),
    ],
)
def test_angle_solver_rejects_invalid_inputs(
    initial_velocity, target_distance, y_initial, gravity
):
    with pytest.raises(ValueError):
        angle_solver(initial_velocity, target_distance, y_initial, gravity)