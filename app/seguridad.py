"""Quién puede usar la API: quien traiga la clave, en una cabecera o con la sesión del panel."""

import hashlib
import hmac
from typing import Annotated

from fastapi import Cookie, Header, HTTPException

from app.config import ajustes

COOKIE = "sesion_agentes"


def clave_correcta(clave: str) -> bool:
    return hmac.compare_digest(clave.encode(), ajustes().clave_api.get_secret_value().encode())


def valor_sesion() -> str:
    """Se calcula a partir de la clave. Si cambias la clave, se cierran todas las sesiones."""
    clave = ajustes().clave_api.get_secret_value().encode()
    return hmac.new(clave, b"sesion-del-panel", hashlib.sha256).hexdigest()


def exigir_acceso(
    x_api_key: Annotated[str, Header()] = "",
    sesion_agentes: Annotated[str, Cookie()] = "",
) -> None:
    if clave_correcta(x_api_key):
        return
    if hmac.compare_digest(sesion_agentes.encode(), valor_sesion().encode()):
        return
    raise HTTPException(401, "Falta la clave de acceso o no es correcta")
