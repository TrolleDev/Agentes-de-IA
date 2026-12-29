"""Las pruebas usan un PostgreSQL de verdad (BASE_DATOS_URL) y la IA simulada."""

import os

os.environ.setdefault("CLAVE_API", "clave-de-pruebas-clave-de-pruebas-1")
os.environ.setdefault("REDIS_URL", "redis://127.0.0.1:1/0")
os.environ["IA_PROVEEDOR"] = "simulada"
os.environ["CRM_PROVEEDOR"] = "simulado"
os.environ["PAUSA_FASES"] = "0"

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import tareas, trabajador
from app.db import abrir_sesion, motor
from app.main import app

LEAD = {
    "nombre": "Marta Rubio",
    "email": "Marta@Clinica.example",
    "empresa": "Clínica Alameda",
    "mensaje": "Queremos contratar la migración del servidor. ¿Nos pasáis presupuesto?",
}


@pytest.fixture(scope="session", autouse=True)
def tablas():
    if not motor().url.database.endswith("_pruebas"):
        pytest.exit("BASE_DATOS_URL debe acabar en _pruebas: las pruebas borran los datos")
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(autouse=True)
def base_limpia(tablas):
    with motor().begin() as conexion:
        conexion.execute(text("TRUNCATE leads, tareas, mensajes, crm_contactos RESTART IDENTITY"))


@pytest.fixture(autouse=True)
def avisos(monkeypatch):
    """Sin Redis: apunta los avisos para que cada prueba decida cuándo se trabaja."""
    apuntados: list[int] = []
    monkeypatch.setattr("app.rutas.leads.avisar", apuntados.extend)
    monkeypatch.setattr(trabajador, "avisar", apuntados.extend)
    return apuntados


@pytest.fixture
def trabajar(avisos):
    """Hace todas las tareas pendientes, incluidas las que vayan saliendo."""

    def hacer():
        while avisos:
            avisos.extend(tareas.ejecutar(avisos.pop(0)))

    return hacer


@pytest.fixture
def cliente():
    return TestClient(app, headers={"X-API-Key": os.environ["CLAVE_API"]})


@pytest.fixture
def anonimo():
    return TestClient(app)


@pytest.fixture
def sesion():
    with abrir_sesion() as s:
        yield s


@pytest.fixture
def lead(cliente):
    respuesta = cliente.post("/api/leads", json=LEAD)
    assert respuesta.status_code == 201
    return respuesta.json()["id"]
