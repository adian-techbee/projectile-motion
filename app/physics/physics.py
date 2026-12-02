import dataclasses
import math


@dataclasses.dataclass
class Projectile:
    initial_velocity: float
    angle: float
    y_initial: float = 0.0
    gravity: float = 9.81

    def __post_init__(self):
        if self.gravity <= 0:
            raise ValueError("Gravity must be greater than 0.")
        if self.y_initial < 0:
            raise ValueError("Initial height (y_initial) cannot be negative.")


def velocity_components(projectile: Projectile):
    angle_rad = math.radians(projectile.angle)
    vx_initial = projectile.initial_velocity * math.cos(angle_rad)
    vy_initial = projectile.initial_velocity * math.sin(angle_rad)
    return vx_initial, vy_initial


def calculate_projectile_motion(projectile: Projectile):
    vx_initial, vy_initial = velocity_components(projectile)
    flight_time = (
        vy_initial + math.sqrt(vy_initial**2 + 2 * projectile.gravity * projectile.y_initial)
    ) / projectile.gravity

    if vy_initial > 0:
        max_height = projectile.y_initial + (vy_initial**2) / (2 * projectile.gravity)
    else:
        max_height = projectile.y_initial

    horizontal_range = vx_initial * flight_time
    return flight_time, max_height, horizontal_range


def generate_trajectory(projectile: Projectile, dt: float = 0.1):
    vx_initial, vy_initial = velocity_components(projectile)
    flight_time, _, horizontal_range = calculate_projectile_motion(projectile)

    step = 0
    t = 0.0
    while t < flight_time:
        x = vx_initial * t
        y = projectile.y_initial + vy_initial * t - 0.5 * projectile.gravity * (t**2)
        yield t, x, max(0.0, y)
        step += 1
        t = step * dt

    # Guarantee the curve touches y = 0 at the exact landing point
    yield flight_time, horizontal_range, 0.0


def velocity_at_time(projectile: Projectile, t: float):
    vx_initial, vy_initial = velocity_components(projectile)
    vx = vx_initial
    vy = vy_initial - projectile.gravity * t
    speed = math.sqrt(vx**2 + vy**2)
    return vx, vy, speed


def compare_launches(*projectiles: Projectile):
    if not projectiles:
        return None
    farthest = projectiles[0]
    best_range = calculate_projectile_motion(farthest)[2]

    for p in projectiles[1:]:
        current_range = calculate_projectile_motion(p)[2]
        if current_range > best_range:
            farthest = p
            best_range = current_range
    return farthest