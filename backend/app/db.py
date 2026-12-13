import os
from collections.abc import Iterator

from sqlalchemy import event
from sqlalchemy.orm import Session as SASession
from sqlmodel import Session, SQLModel, create_engine

from . import models

DATABASE_URL = os.getenv("ATHAR_DATABASE_URL", "sqlite:///./athar.db")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)


@event.listens_for(SASession, "before_flush")
def _audit_is_append_only(session, flush_context, instances):
    """Le journal d'audit ne se modifie ni ne se supprime."""
    for obj in list(session.dirty) + list(session.deleted):
        if isinstance(obj, models.AuditLog):
            raise PermissionError("audit_log is append-only")


def init_db() -> None:
    SQLModel.metadata.create_all(engine)


def reset_db() -> None:
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session
