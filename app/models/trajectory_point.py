from app.database import Base
from sqlalchemy import DateTime, Float, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

class TrajectoryPoint(Base):
    __tablename__ = "trajectory_points"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    x: Mapped[float] = mapped_column(Float)
    y: Mapped[float] = mapped_column(Float)
    time: Mapped[float] = mapped_column(Float)

    simulation_id: Mapped[int] = mapped_column(Integer, ForeignKey("simulations.id"))

    simulation: Mapped["Simulation"] = relationship(back_populates="trajectory")
