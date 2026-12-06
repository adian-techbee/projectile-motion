from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.simulation import (
    SimulationCreate,
    SimulationSchema,
    SimulationUpdate,
)
from app.services import simulation_service

router = APIRouter(prefix="/simulations", tags=["simulations"])


@router.get("/", response_model=list[SimulationSchema])
def list_simulations(db: Session = Depends(get_db)):
    return simulation_service.list_simulations(db)


@router.get("/{simulation_id}", response_model=SimulationSchema)
def get_simulation(simulation_id: int, db: Session = Depends(get_db)):
    simulation = simulation_service.get_simulation(db, simulation_id)
    if simulation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Simulation not found",
        )
    return simulation


@router.post(
    "/",
    response_model=SimulationSchema,
    status_code=status.HTTP_201_CREATED,
)
def create_simulation(
    data: SimulationCreate,
    db: Session = Depends(get_db),
):
    return simulation_service.create_simulation(db, data)


@router.post(
    "/run",
    response_model=SimulationSchema,
    status_code=status.HTTP_201_CREATED,
)
def run_simulation(
    data: SimulationCreate,
    db: Session = Depends(get_db),
):
    return simulation_service.create_simulation(db, data)


@router.patch("/{simulation_id}", response_model=SimulationSchema)
def update_simulation(
    simulation_id: int,
    data: SimulationUpdate,
    db: Session = Depends(get_db),
):
    simulation = simulation_service.update_simulation(db, simulation_id, data)
    if simulation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Simulation not found",
        )
    return simulation


@router.delete("/{simulation_id}")
def delete_simulation(simulation_id: int, db: Session = Depends(get_db)):
    deleted = simulation_service.delete_simulation(db, simulation_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Simulation not found",
        )
    return {"message": "Simulation deleted successfully"}
