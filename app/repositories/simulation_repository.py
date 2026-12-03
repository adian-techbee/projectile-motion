from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.simulation import Simulation
from app.models.trajectory_point import TrajectoryPoint


def _commit(db: Session) -> None:
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise


def create_simulation(
    db: Session,
    data: dict[str, object],
    trajectory_points: list[dict[str, float]] | None = None,
) -> Simulation:
    simulation = Simulation(**data)
    if trajectory_points is not None:
        simulation.trajectory = [
            TrajectoryPoint(**point) for point in trajectory_points
        ]

    db.add(simulation)
    _commit(db)
    db.refresh(simulation)
    return simulation


def get_simulation_by_id(db: Session, simulation_id: int) -> Simulation | None:
    return db.get(Simulation, simulation_id)


def list_simulations(db: Session) -> list[Simulation]:
    return list(db.scalars(select(Simulation)).all())


def update_simulation(
    db: Session,
    simulation_id: int,
    data: dict[str, object],
    trajectory_points: list[dict[str, float]] | None = None,
) -> Simulation | None:
    simulation = get_simulation_by_id(db, simulation_id)
    if simulation is None:
        return None

    for field, value in data.items():
        setattr(simulation, field, value)
    if trajectory_points is not None:
        simulation.trajectory = [
            TrajectoryPoint(**point) for point in trajectory_points
        ]

    _commit(db)
    db.refresh(simulation)
    return simulation


def delete_simulation(db: Session, simulation_id: int) -> bool:
    simulation = get_simulation_by_id(db, simulation_id)
    if simulation is None:
        return False

    db.delete(simulation)
    _commit(db)
    return True


def list_trajectory_points(
    db: Session, simulation_id: int
) -> list[TrajectoryPoint]:
    statement = (
        select(TrajectoryPoint)
        .where(TrajectoryPoint.simulation_id == simulation_id)
        .order_by(TrajectoryPoint.time)
    )
    return list(db.scalars(statement).all())
