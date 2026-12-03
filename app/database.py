import os
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


database_url = os.getenv("DATABASE_URL", "sqlite:///./projectile_motion.db")

connect_args = {"check_same_thread": False}  if database_url.startswith("sqlite") else {}

engine = create_engine(database_url, connect_args=connect_args,echo=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    pass

def get_db():
    with SessionLocal() as session:
        yield session

