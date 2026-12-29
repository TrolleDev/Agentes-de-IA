from fastapi import APIRouter, HTTPException, Response

from app.esquemas import Clave
from app.seguridad import COOKIE, clave_correcta, valor_sesion

rutas = APIRouter(prefix="/api/sesion", tags=["acceso"])


@rutas.post("", status_code=204)
def entrar(datos: Clave, respuesta: Response) -> None:
    """Cambia la clave por una cookie que el código de la página no puede leer."""
    if not clave_correcta(datos.clave):
        raise HTTPException(401, "La clave no es correcta")
    respuesta.set_cookie(
        COOKIE, valor_sesion(), max_age=30 * 24 * 3600, httponly=True, samesite="strict"
    )


@rutas.delete("", status_code=204)
def salir(respuesta: Response) -> None:
    respuesta.delete_cookie(COOKIE, httponly=True, samesite="strict")
