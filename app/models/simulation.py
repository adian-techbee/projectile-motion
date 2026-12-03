from datetime import datetime, timezone
from sqlalchemy import DateTime, Float, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

class Simulation(Base):
    __tablename__ = "simulations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    initial_velocity:Mapped[float] = mapped_column(Float)
    angle:Mapped[float] = mapped_column(Float)
    y_initial:Mapped[float] = mapped_column(Float)
    gravity:Mapped[float] = mapped_column(Float)
    flight_time:Mapped[float] = mapped_column(Float)
    horizontal_range:Mapped[float] = mapped_column(Float)
    impact_speed:Mapped[float] = mapped_column(Float)
    max_height:Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(
    DateTime(timezone=True),
    default=lambda: datetime.now(timezone.utc),
    )

    trajectory: Mapped[list["TrajectoryPoint"]] = relationship(
        back_populates="simulation",
        cascade="all, delete-orphan",
    )