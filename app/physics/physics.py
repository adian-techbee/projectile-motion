import dataclasses
import math


@dataclasses.dataclass
class Projectile:
    initial_velocity: float
    angle: float
    y_initial: float = 0.0
    gravity: float = 9.81

    def __post_init__(self):
        if not math.isfinite(self.initial_velocity) or self.initial_velocity < 0:
            raise ValueError("Initial velocity must be finite and non-negative.")
        if not math.isfinite(self.angle):
            raise ValueError("Angle must be finite.")
        if not math.isfinite(self.gravity) or self.gravity <= 0:
            raise ValueError("Gravity must be finite and greater than 0.")
        if not math.isfinite(self.y_initial) or self.y_initial < 0:
            raise ValueError("Initial height (y_initial) must be finite and non-negative.")


@dataclasses.dataclass(frozen=True)
class AirResistanceResult:
    trajectory: tuple[tuple[float, float, float], ...]
    impact_speed_m_s: float
    max_height_m: float

    @property
    def flight_time_s(self) -> float:
        return self.trajectory[-1][0]

    @property
    def horizontal_displacement_m(self) -> float:
        return self.trajectory[-1][1]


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
    if not math.isfinite(dt) or dt <= 0:
        raise ValueError("Time step dt must be a finite positive number.")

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


def simulate_with_air_resistance(
    projectile: Projectile,
    mass_kg: float,
    diameter_m: float,
    drag_coefficient: float = 0.47,
    air_density_kg_m3: float = 1.225,
    wind_east_m_s: float = 0.0,
    dt: float = 0.01,
) -> AirResistanceResult:
    """Integrate 2D motion with quadratic drag and optional eastward wind."""
    parameters = (
        ("mass_kg", mass_kg, 0.0, False),
        ("diameter_m", diameter_m, 0.0, False),
        ("drag_coefficient", drag_coefficient, 0.0, True),
        ("air_density_kg_m3", air_density_kg_m3, 0.0, False),
    )
    for name, value, minimum, inclusive in parameters:
        if not math.isfinite(value) or value < minimum or (
            not inclusive and value == minimum
        ):
            comparison = "non-negative" if inclusive else "positive"
            raise ValueError(f"{name} must be finite and {comparison}.")
    if not math.isfinite(wind_east_m_s):
        raise ValueError("wind_east_m_s must be finite.")
    if not math.isfinite(dt) or dt <= 0:
        raise ValueError("Time step dt must be a finite positive number.")

    vx_initial, vy_initial = velocity_components(projectile)
    points = [(0.0, 0.0, projectile.y_initial)]
    if projectile.y_initial == 0 and vy_initial <= 0:
        return AirResistanceResult(
            trajectory=tuple(points),
            impact_speed_m_s=math.hypot(vx_initial, vy_initial),
            max_height_m=projectile.y_initial,
        )

    drag_factor = (
        0.5
        * air_density_kg_m3
        * drag_coefficient
        * math.pi
        * (diameter_m / 2) ** 2
        / mass_kg
    )
    state = (0.0, projectile.y_initial, vx_initial, vy_initial)

    def derivative(
        current: tuple[float, float, float, float],
    ) -> tuple[float, float, float, float]:
        _, _, vx, vy = current
        relative_vx = vx - wind_east_m_s
        relative_speed = math.hypot(relative_vx, vy)
        acceleration_x = -drag_factor * relative_speed * relative_vx
        acceleration_y = (
            -projectile.gravity - drag_factor * relative_speed * vy
        )
        return vx, vy, acceleration_x, acceleration_y

    def add_scaled(
        current: tuple[float, float, float, float],
        change: tuple[float, float, float, float],
        scale: float,
    ) -> tuple[float, float, float, float]:
        return (
            current[0] + scale * change[0],
            current[1] + scale * change[1],
            current[2] + scale * change[2],
            current[3] + scale * change[3],
        )

    time = 0.0
    for _ in range(100_000):
        k1 = derivative(state)
        k2 = derivative(add_scaled(state, k1, dt / 2))
        k3 = derivative(add_scaled(state, k2, dt / 2))
        k4 = derivative(add_scaled(state, k3, dt))
        next_state = (
            state[0] + dt * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]) / 6,
            state[1] + dt * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]) / 6,
            state[2] + dt * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2]) / 6,
            state[3] + dt * (k1[3] + 2 * k2[3] + 2 * k3[3] + k4[3]) / 6,
        )
        next_time = time + dt

        if not all(math.isfinite(value) for value in next_state):
            raise ValueError("The simulation produced non-finite trajectory values.")

        _, next_y, next_vx, next_vy = next_state
        if next_y <= 0:
            _, current_y, current_vx, current_vy = state
            fraction = (
                current_y / (current_y - next_y) if current_y > 0 else 0.0
            )
            impact_time = time + fraction * dt
            impact_x = state[0] + fraction * (next_state[0] - state[0])
            impact_vx = current_vx + fraction * (next_vx - current_vx)
            impact_vy = current_vy + fraction * (next_vy - current_vy)
            points.append((impact_time, impact_x, 0.0))
            return AirResistanceResult(
                trajectory=tuple(points),
                impact_speed_m_s=math.hypot(impact_vx, impact_vy),
                max_height_m=max(point[2] for point in points),
            )

        points.append((next_time, next_state[0], next_y))
        state = next_state
        time = next_time

    raise ValueError("The simulation did not reach the ground within the step limit.")


def velocity_at_time(projectile: Projectile, t: float):
    vx_initial, vy_initial = velocity_components(projectile)
    vx = vx_initial
    vy = vy_initial - projectile.gravity * t
    speed = math.sqrt(vx**2 + vy**2)
    return vx, vy, speed

def angle_solver(
    initial_velocity: float,
    target_distance: float,
    y_initial: float = 0.0,
    gravity: float = 9.81,
) -> list[float]:
    parameters = (
        ("initial_velocity", initial_velocity, 0.0),
        ("target_distance", target_distance, 0.0),
        ("y_initial", y_initial, 0.0),
        ("gravity", gravity, 0.0),
    )
    for name, value, minimum in parameters:
        if not math.isfinite(value) or value < minimum or (
            name != "y_initial" and value == minimum
        ):
            comparison = "non-negative" if name == "y_initial" else "positive"
            raise ValueError(f"{name} must be finite and {comparison}.")

    a = gravity * target_distance**2 / (2 * initial_velocity**2)
    b = -target_distance
    c = a - y_initial
    discriminant = b**2 - 4 * a * c
    tolerance = 1e-12 * max(b**2, abs(4 * a * c), 1.0)

    if discriminant < -tolerance:
        return []
    if abs(discriminant) <= tolerance:
        discriminant = 0.0

    roots = (
        (-b + math.sqrt(discriminant)) / (2 * a),
        (-b - math.sqrt(discriminant)) / (2 * a),
    )
    angles = sorted(
        math.degrees(math.atan(root))
        for root in roots
        if root >= 0
    )
    return angles[:1] if discriminant == 0 else angles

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