from sqlalchemy.orm import Session

from app.physics.physics import (
    Projectile,
    calculate_projectile_motion,
    generate_trajectory,
    velocity_at_time,
)
from app.repositories import simulation_repository
from app.schemas.simulation import SimulationCreate


def create_simulation(db: Session, data: SimulationCreate):
    projectile = Projectile(
        initial_velocity=data.initial_velocity,
        angle=data.angle,
        y_initial=data.y_initial,
        gravity=data.gravity,
    )

    flight_time, max_height, horizontal_range = calculate_projectile_motion(projectile)
    _, _, impact_speed = velocity_at_time(projectile, flight_time)
    simulation_data = {
        **data.model_dump(),
        "flight_time": flight_time,
        "max_height": max_height,
        "horizontal_range": horizontal_range,
        "impact_speed": impact_speed,
    }

    step = flight_time / 100 if flight_time > 0 else 0.1
    points = [
        {"time": time, "x": x, "y": y}
        for time, x, y in generate_trajectory(projectile, dt=step)
    ]

    return simulation_repository.create_simulation(db, simulation_data, points)


def update_simulation(db: Session, simulation_id: int, data: SimulationCreate):
    existing_simulation = simulation_repository.get_simulation(db, simulation_id)
    if existing_simulation is None:
        return None

    inputs = {
        "initial_velocity": existing_simulation.initial_velocity,
        "angle": existing_simulation.angle,
        "y_initial": existing_simulation.y_initial,
        "gravity": existing_simulation.gravity,
    }
    data.model_dump(exclude_unset=True, exclude_none=True)

    projectile = Projectile(**inputs)
    flight_time, max_height, horizontal_range = calculate_projectile_motion(projectile)
    _, _, impact_speed = velocity_at_time(projectile, flight_time)
    simulation_data = {
        **inputs,
        "flight_time": flight_time,
        "max_height": max_height,
        "horizontal_range": horizontal_range,
        "impact_speed": impact_speed,
    }

    step = flight_time / 100 if flight_time > 0 else 0.1
    points = [
        {"time": time, "x": x, "y": y}
        for time, x, y in generate_trajectory(projectile, dt=step)
    ]

    return simulation_repository.update_simulation(
        db, simulation_id, simulation_data, points
    )