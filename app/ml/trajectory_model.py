import dataclasses
import functools
import random

import numpy as np

from app.physics.physics import Projectile, calculate_projectile_motion, velocity_components


@dataclasses.dataclass(frozen=True)
class AccuracyMetrics:
    mae_m: float
    rmse_m: float
    test_samples: int


class TrajectoryModel:
    def __init__(self, coefficients: np.ndarray):
        self.coefficients = coefficients

    def predict(self, projectile: Projectile, time: float) -> tuple[float, float]:
        if not np.isfinite(time) or time < 0:
            raise ValueError("Time must be a finite non-negative number.")
        vx, vy = velocity_components(projectile)
        features = [vx * time, projectile.y_initial, vy * time, projectile.gravity * time**2, 1]
        x, y = np.asarray(features) @ self.coefficients
        return float(x), max(0.0, float(y))

    def predict_trajectory(
        self, projectile: Projectile, steps: int = 101
    ) -> list[tuple[float, float, float]]:
        if steps < 2:
            raise ValueError("A predicted trajectory requires at least two steps.")
        flight_time = calculate_projectile_motion(projectile)[0]
        return [
            (time, *self.predict(projectile, time))
            for time in np.linspace(0.0, flight_time, steps)
        ]


def _projectiles(count: int, seed: int) -> list[Projectile]:
    rng = random.Random(seed)
    return [
        Projectile(
            initial_velocity=rng.uniform(5, 100),
            angle=rng.uniform(5, 85),
            y_initial=rng.uniform(0, 20),
            gravity=rng.uniform(9.5, 10.1),
        )
        for _ in range(count)
    ]


def _samples(projectiles: list[Projectile]) -> tuple[np.ndarray, np.ndarray]:
    features, targets = [], []
    for projectile in projectiles:
        flight_time = calculate_projectile_motion(projectile)[0]
        vx, vy = velocity_components(projectile)
        for fraction in np.linspace(0, 1, 25):
            time = fraction * flight_time
            features.append(
                [vx * time, projectile.y_initial, vy * time, projectile.gravity * time**2, 1]
            )
            targets.append(
                [vx * time, max(0, projectile.y_initial + vy * time - 0.5 * projectile.gravity * time**2)]
            )
    return np.asarray(features), np.asarray(targets)


def _evaluate(model: TrajectoryModel, projectiles: list[Projectile]) -> AccuracyMetrics:
    features, targets = _samples(projectiles)
    predictions = np.asarray(
        [model.predict(p, fraction * calculate_projectile_motion(p)[0])
         for p in projectiles
         for fraction in np.linspace(0, 1, 25)]
    )
    errors = predictions - targets
    return AccuracyMetrics(
        mae_m=float(np.mean(np.abs(errors))),
        rmse_m=float(np.sqrt(np.mean(errors**2))),
        test_samples=len(features),
    )


@functools.lru_cache(maxsize=1)
def get_trained_model() -> tuple[TrajectoryModel, AccuracyMetrics]:
    training_features, training_targets = _samples(_projectiles(200, seed=42))
    coefficients, *_ = np.linalg.lstsq(training_features, training_targets, rcond=None)
    model = TrajectoryModel(coefficients)
    return model, _evaluate(model, _projectiles(50, seed=43))
