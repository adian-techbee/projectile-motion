import dataclasses

from fastapi import FastAPI
from pydantic import BaseModel, Field

from app.ml.trajectory_model import get_trained_model
from app.physics.physics import Projectile

app = FastAPI()


class ProjectileData(BaseModel):
    initial_velocity: float = Field(ge=0)
    angle: float
    y_initial: float = Field(default=0.0, ge=0)
    gravity: float = Field(default=9.81, gt=0)


@app.post("/projectile_motion")
def projectile_motion(data: ProjectileData):
    projectile = Projectile(
        initial_velocity=data.initial_velocity,
        angle=data.angle,
        y_initial=data.y_initial,
        gravity=data.gravity,
    )
    model, accuracy = get_trained_model()
    trajectory = model.predict_trajectory(projectile)
    return {
        "trajectory": [
            {"time": time, "x": x, "y": y} for time, x, y in trajectory
        ],
        "accuracy": dataclasses.asdict(accuracy),
        "accuracy_basis": "Held-out synthetic trajectories from the ideal-physics simulator.",
    }


@app.get("/projectile_motion/evaluate")
def evaluate_model():
    _, accuracy = get_trained_model()
    return {
        **dataclasses.asdict(accuracy),
        "basis": "Held-out synthetic trajectories from the ideal-physics simulator.",
    }
