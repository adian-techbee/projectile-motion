from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class TrajectoryPointSchema(BaseModel):
    x: float = Field(..., description="The x-coordinate of the trajectory point.")
    y: float = Field(..., description="The y-coordinate of the trajectory point.")
    time: float = Field(..., description="The time at which the trajectory point is recorded.")

class SimulationSchema(BaseModel):
    id: int
    initial_velocity: float = Field(..., description="The initial velocity of the projectile.")
    angle: float = Field(..., description="The launch angle of the projectile in degrees.")
    y_initial: float = Field(..., description="The initial height from which the projectile is launched.")
    gravity: float = Field(..., description="The acceleration due to gravity.")
    flight_time: float = Field(..., description="The total time of flight of the projectile.")
    horizontal_range: float = Field(..., description="The horizontal distance traveled by the projectile.")
    impact_speed: float = Field(..., description="The speed of the projectile at impact.")
    max_height: float = Field(..., description="The maximum height reached by the projectile.")
    created_at: datetime = Field(..., description="The timestamp when the simulation was created.")

    trajectory: list[TrajectoryPointSchema] = Field(..., description="A list of trajectory points representing the path of the projectile.")

    model_config = ConfigDict(from_attributes=True)

class SimulationCreate(BaseModel):
    initial_velocity: float = Field(..., ge=0, allow_inf_nan=False)
    angle: float = Field(..., allow_inf_nan=False)
    y_initial: float = Field(default=0.0, ge=0, allow_inf_nan=False)
    gravity: float = Field(default=9.81, gt=0, allow_inf_nan=False)


class SimulationUpdate(BaseModel):
    initial_velocity: float | None = Field(
        default=None, ge=0, allow_inf_nan=False
    )
    angle: float | None = Field(default=None, allow_inf_nan=False)
    y_initial: float | None = Field(
        default=None, ge=0, allow_inf_nan=False
    )
    gravity: float | None = Field(default=None, gt=0, allow_inf_nan=False)