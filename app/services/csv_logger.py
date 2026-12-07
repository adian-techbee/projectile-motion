import csv
from datetime import datetime
from pathlib import Path

from app.physics import physics

DEFAULT_LOG_PATH = Path(__file__).resolve().parents[2]  / "launches" / "launches.csv"

HEADERS = [
    "timestamp",
    "initial_velocity",
    "angle",
    "y_initial",
    "gravity",
    "flight_time",
    "max_height",
    "horizontal_range",
    "impact_speed",
]


def log_launch(
    proj: physics.Projectile,
    filename: str | Path = DEFAULT_LOG_PATH,
    *,
    metrics: tuple[float, float, float, float] | None = None,
):
    file_path = Path(filename)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not file_path.exists() or file_path.stat().st_size == 0
    if metrics is None:
        flight_time, max_height, horizontal_range = (
            physics.calculate_projectile_motion(proj)
        )
        _, _, impact_speed = physics.velocity_at_time(proj, flight_time)
    else:
        flight_time, max_height, horizontal_range, impact_speed = metrics
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open(file_path, mode="a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        if write_header:
            writer.writerow(HEADERS)
        writer.writerow([
            timestamp,
            proj.initial_velocity,
            proj.angle,
            proj.y_initial,
            proj.gravity,
            round(flight_time, 2),
            round(max_height, 2),
            round(horizontal_range, 2),
            round(impact_speed, 2),
        ])


def show_stats(filename: str | Path = DEFAULT_LOG_PATH):
    total_launches = 0
    longest_range = 0.0

    with open(filename, mode="r", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            total_launches += 1
            current_range = float(row["horizontal_range"])

            if current_range > longest_range:
                longest_range = current_range

    print(f"Total launches: {total_launches}")
    print(f"Longest range: {longest_range} m")


def get_summary(filename: str | Path = DEFAULT_LOG_PATH):
    total_launches = 0
    longest_range = 0.0
    highest_height = 0.0
    total_flight_time = 0.0 
    with open(filename, mode="r", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            total_launches += 1
            current_range = float(row["horizontal_range"])
            current_height = float(row["max_height"])
            current_time = float(row["flight_time"])

            if longest_range < current_range:
                longest_range = current_range

            if highest_height < current_height:
                highest_height = current_height

            total_flight_time += current_time
        if total_launches > 0:
                avg_flight_time = total_flight_time / total_launches
        else:
                avg_flight_time = 0.0

    return {
    "total_launches": total_launches,
    "longest_range": longest_range,
    "highest_height": highest_height,
    "avg_flight_time": round(avg_flight_time, 2),
}

if __name__ == "__main__":
    print(get_summary())
    show_stats()
