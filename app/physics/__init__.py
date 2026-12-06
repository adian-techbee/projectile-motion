from app.physics import physics
from app.physics.physics import (
    AirResistanceResult,
    Projectile,
    calculate_projectile_motion,
    compare_launches,
    generate_trajectory,
    simulate_with_air_resistance,
    velocity_at_time,
    velocity_components,
)

__all__ = [
    "AirResistanceResult",
    "Projectile",
    "calculate_projectile_motion",
    "compare_launches",
    "generate_trajectory",
    "physics",
    "simulate_with_air_resistance",
    "velocity_at_time",
    "velocity_components",
]