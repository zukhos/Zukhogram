from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import settings


connect_args = {}
if settings.database_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(settings.database_url, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables() -> None:
    from . import models  # noqa: F401

    Base.metadata.create_all(bind=engine)


def check_database() -> None:
    try:
        with engine.connect():
            pass
    except OperationalError as exc:
        raise RuntimeError(
            "Cannot connect to PostgreSQL. Check ZUKHOGRAM_DATABASE_URL "
            "or run initZukhogramDatabase.py after creating the PostgreSQL user."
        ) from exc


def db_session() -> Session:
    return SessionLocal()
