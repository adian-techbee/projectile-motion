from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.simulation import Simulation


def get_simulation_by_id(db: Session, simulation_id: int) -> Simulation | None:
    return db.get(Simulation, simulation_id)


def list_simulations(db: Session) -> list[Simulation]:
    return db.scalars(select(Simulation)).all()