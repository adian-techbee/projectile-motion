import csv

from app.physics.physics import Projectile
from app.services.csv_logger import log_launch


def test_log_launch_accepts_metrics_from_drag_simulation(tmp_path):
    log_path = tmp_path / "launches.csv"

    log_launch(
        Projectile(initial_velocity=20, angle=45),
        filename=log_path,
        metrics=(1.5, 10.0, 20.0, 12.0),
    )

    with log_path.open(newline="", encoding="utf-8") as file:
        row = next(csv.DictReader(file))

    assert float(row["flight_time"]) == 1.5
    assert float(row["max_height"]) == 10.0
    assert float(row["horizontal_range"]) == 20.0
    assert float(row["impact_speed"]) == 12.0
