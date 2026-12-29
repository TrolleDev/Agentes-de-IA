"""Conexión con PostgreSQL."""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.config import ajustes


@lru_cache
def motor() -> Engine:
    return create_engine(
        ajustes().base_datos_url.get_secret_value(),
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5},
    )


def abrir_sesion() -> Session:
    return Session(motor(), expire_on_commit=False)


def sesion_http() -> Iterator[Session]:
    """Una sesión por petición. FastAPI la cierra al terminar."""
    with abrir_sesion() as sesion:
        yield sesion
