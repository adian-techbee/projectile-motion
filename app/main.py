from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field, model_validator

from app.api.simulations import router as simulations_router
from app.physics.physics import (
    Projectile,
    angle_solver,
    calculate_projectile_motion,
    generate_trajectory,
    simulate_with_air_resistance,
)
from app.services.weather_service import WeatherServiceError, get_current_wind

app = FastAPI()
app.include_router(simulations_router)


class ProjectileData(BaseModel):
    initial_velocity: float = Field(ge=0, allow_inf_nan=False)
    angle: float = Field(allow_inf_nan=False)
    y_initial: float = Field(default=0.0, ge=0, allow_inf_nan=False)
    gravity: float = Field(default=9.81, gt=0, allow_inf_nan=False)


class TargetProjectileData(BaseModel):
    initial_velocity: float = Field(gt=0, allow_inf_nan=False)
    target_distance: float = Field(gt=0, allow_inf_nan=False)
    y_initial: float = Field(default=0.0, ge=0, allow_inf_nan=False)
    gravity: float = Field(default=9.81, gt=0, allow_inf_nan=False)


class WeatherProjectileData(ProjectileData):
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)


class RealisticProjectileData(ProjectileData):
    mass_kg: float = Field(gt=0, allow_inf_nan=False)
    diameter_m: float = Field(gt=0, allow_inf_nan=False)
    drag_coefficient: float = Field(default=0.47, ge=0, allow_inf_nan=False)
    latitude: float | None = Field(default=None, ge=-90, le=90, allow_inf_nan=False)
    longitude: float | None = Field(default=None, ge=-180, le=180, allow_inf_nan=False)

    @model_validator(mode="after")
    def coordinates_must_be_provided_together(self) -> "RealisticProjectileData":
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("latitude and longitude must be provided together")
        return self


@app.post("/projectile_motion")
def projectile_motion(data: ProjectileData):
    projectile = Projectile(
        initial_velocity=data.initial_velocity,
        angle=data.angle,
        y_initial=data.y_initial,
        gravity=data.gravity,
    )
    flight_time = calculate_projectile_motion(projectile)[0]
    step = flight_time / 100 if flight_time > 0 else 0.1
    trajectory = generate_trajectory(projectile, dt=step)
    return {
        "trajectory": [
            {"time": time, "x": x, "y": y} for time, x, y in trajectory
        ],
        "physics_basis": "Ideal projectile motion without air resistance or wind.",
    }


@app.post("/projectile_motion/weather")
def projectile_motion_with_weather(data: WeatherProjectileData):
    try:
        wind = get_current_wind(data.latitude, data.longitude)
    except WeatherServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Weather data is temporarily unavailable.",
        ) from exc

    projectile = Projectile(
        initial_velocity=data.initial_velocity,
        angle=data.angle,
        y_initial=data.y_initial,
        gravity=data.gravity,
    )
    flight_time, max_height, ideal_range = calculate_projectile_motion(projectile)
    eastward_wind = wind.eastward_component_m_s
    wind_drift = eastward_wind * flight_time
    step = flight_time / 100 if flight_time > 0 else 0.1
    trajectory = [
        {"time": time, "x": x + eastward_wind * time, "y": y}
        for time, x, y in generate_trajectory(projectile, dt=step)
    ]

    return {
        "trajectory": trajectory,
        "flight_time_s": flight_time,
        "max_height_m": max_height,
        "ideal_horizontal_range_m": ideal_range,
        "wind_drift_m": wind_drift,
        "horizontal_displacement_m": ideal_range + wind_drift,
        "wind": {
            "speed_m_s": wind.speed_m_s,
            "direction_degrees": wind.direction_degrees,
            "eastward_component_m_s": eastward_wind,
        },
        "model": (
            "Approximate constant east-west wind drift; "
            "does not model aerodynamic drag."
        ),
    }


@app.post("/projectile_motion/realistic")
def realistic_projectile_motion(data: RealisticProjectileData):
    wind = None
    if data.latitude is not None and data.longitude is not None:
        try:
            wind = get_current_wind(data.latitude, data.longitude)
        except WeatherServiceError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Weather data is temporarily unavailable.",
            ) from exc

    try:
        result = simulate_with_air_resistance(
            Projectile(
                initial_velocity=data.initial_velocity,
                angle=data.angle,
                y_initial=data.y_initial,
                gravity=data.gravity,
            ),
            mass_kg=data.mass_kg,
            diameter_m=data.diameter_m,
            drag_coefficient=data.drag_coefficient,
            wind_east_m_s=wind.eastward_component_m_s if wind is not None else 0.0,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    return {
        "trajectory": [
            {"time": time, "x": x, "y": y}
            for time, x, y in result.trajectory
        ],
        "flight_time_s": result.flight_time_s,
        "max_height_m": result.max_height_m,
        "horizontal_displacement_m": result.horizontal_displacement_m,
        "impact_speed_m_s": result.impact_speed_m_s,
        "air_resistance": {
            "mass_kg": data.mass_kg,
            "diameter_m": data.diameter_m,
            "drag_coefficient": data.drag_coefficient,
            "air_density_kg_m3": 1.225,
        },
        "wind": (
            {
                "speed_m_s": wind.speed_m_s,
                "direction_degrees": wind.direction_degrees,
                "eastward_component_m_s": wind.eastward_component_m_s,
            }
            if wind is not None
            else None
        ),
        "model": (
            "Quadratic air resistance with RK4 integration; vertical wind is "
            "ignored. Air density is fixed at 1.225 kg/m^3."
        ),
    }
@app.post("/projectile_motion/target")
def projectile_motion_target(data: TargetProjectileData):
    try:
        angles = angle_solver(
            initial_velocity=data.initial_velocity,
            target_distance=data.target_distance,
            y_initial=data.y_initial,
            gravity=data.gravity,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    solutions = []
    for angle in angles:
        projectile = Projectile(
            initial_velocity=data.initial_velocity,
            angle=angle,
            y_initial=data.y_initial,
            gravity=data.gravity,
        )
        flight_time, max_height, horizontal_range = calculate_projectile_motion(
            projectile
        )
        step = flight_time / 100 if flight_time > 0 else 0.1
        solutions.append(
            {
                "angle_degrees": angle,
                "flight_time_s": flight_time,
                "max_height_m": max_height,
                "horizontal_range_m": horizontal_range,
                "trajectory": [
                    {"time": time, "x": x, "y": y}
                    for time, x, y in generate_trajectory(projectile, dt=step)
                ],
            }
        )

    return {
        "reachable": bool(solutions),
        "solutions": solutions,
        "model": "Ideal projectile motion without air resistance or wind.",
    }