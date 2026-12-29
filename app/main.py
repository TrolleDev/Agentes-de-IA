"""La API y el panel."""

from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import ajustes
from app.db import sesion_http
from app.rutas import acceso, leads, panel

ajustes()  # Si falta configuración, mejor no arrancar que fallar con la primera visita.

app = FastAPI(title="Agentes de IA")
app.include_router(acceso.rutas)
app.include_router(leads.rutas)
app.include_router(panel.rutas)

CABECERAS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
}
CSP = "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"


@app.middleware("http")
async def cabeceras_de_seguridad(peticion: Request, seguir):
    respuesta = await seguir(peticion)
    respuesta.headers.update(CABECERAS)
    # /docs carga su aspecto desde otra web y con esta regla se vería en blanco.
    if peticion.url.path != "/docs":
        respuesta.headers["Content-Security-Policy"] = CSP
    if peticion.url.path.startswith("/api"):
        respuesta.headers["Cache-Control"] = "no-store"
    else:
        respuesta.headers.setdefault("Cache-Control", "no-cache")
    return respuesta


@app.get("/salud", tags=["salud"])
def salud() -> dict[str, str]:
    """Responde si la API está viva. La usan Docker y Uptime Kuma."""
    return {"estado": "ok"}


@app.get("/salud/completa", tags=["salud"])
def salud_completa(sesion: Annotated[Session, Depends(sesion_http)]) -> dict[str, str]:
    """Responde si además funciona la base de datos."""
    try:
        sesion.execute(text("SELECT 1"))
    except SQLAlchemyError as e:
        raise HTTPException(503, "La base de datos no responde") from e
    return {"estado": "ok"}


# Al final: atiende la raíz, y lo anterior tiene preferencia.
app.mount("/", StaticFiles(directory=Path(__file__).parent / "panel", html=True), name="panel")
