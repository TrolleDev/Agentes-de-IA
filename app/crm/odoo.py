"""Odoo por su API JSON-2, la que sustituye a XML-RPC desde Odoo 19."""

import html
from typing import Any

import httpx2 as httpx

from app.config import ajustes
from app.errores import ErrorDefinitivo, ErrorTemporal
from app.ia.base import DatosLead

PREFIJO = "ODOO-"
# Odoo esconde los leads perdidos si no se le pide lo contrario.
CON_PERDIDOS = {"active_test": False}


def estrellas(puntuacion: int | None) -> str:
    """La prioridad de Odoo va de 0 a 3 estrellas."""
    if puntuacion is None or puntuacion < 40:
        return "0"
    if puntuacion < 70:
        return "1"
    return "3" if puntuacion >= 90 else "2"


class CRMOdoo:
    def __init__(self, transporte: httpx.BaseTransport | None = None) -> None:
        self._cliente = httpx.Client(
            base_url=ajustes().odoo_url,
            timeout=30,
            transport=transporte,
            headers={
                "Authorization": f"bearer {ajustes().odoo_api_key.get_secret_value()}",
                "X-Odoo-Database": ajustes().odoo_bd,
            },
        )

    def guardar_contacto(self, lead: DatosLead) -> str:
        # Si ya está, no se toca: puede que alguien haya cambiado la ficha a mano.
        encontrados = self._llamar(
            "search",
            domain=[["email_normalized", "=", lead.email]],
            limit=1,
            context=CON_PERDIDOS,
        )
        if encontrados:
            return f"{PREFIJO}{encontrados[0]}"
        nuevos = self._llamar(
            "create",
            vals_list=[self._ficha(lead)],
            context={"mail_auto_subscribe_no_notify": True},
        )
        return f"{PREFIJO}{nuevos[0]}"

    def _ficha(self, lead: DatosLead) -> dict[str, Any]:
        # El mensaje lo ha escrito un desconocido y Odoo lo muestra como HTML: hay que escaparlo.
        parrafos = [
            ("Mensaje", lead.mensaje),
            ("Resumen", lead.resumen),
            (f"Puntuación: {lead.puntuacion} de 100", lead.motivo),
        ]
        descripcion = "".join(
            f"<p><b>{html.escape(t)}</b><br>{html.escape(texto).replace('\n', '<br>')}</p>"
            for t, texto in parrafos
        )
        return {
            "type": "opportunity",
            "name": (lead.resumen or lead.nombre)[:120],
            "contact_name": lead.nombre,
            "partner_name": lead.empresa,
            "email_from": lead.email,
            "priority": estrellas(lead.puntuacion),
            "description": descripcion,
            # Odoo solo enseña de entrada los leads propios: sin asignar parecería que no hay.
            "user_id": self._comercial(),
        }

    def _comercial(self) -> int | bool:
        usuario = [["login", "=", ajustes().odoo_comercial]]
        return next(iter(self._llamar("search", "res.users", domain=usuario, limit=1)), False)

    def sigue_abierto(self, crm_id: str) -> bool:
        if not crm_id.startswith(PREFIJO):
            return True
        fichas = self._llamar(
            "search_read",
            domain=[["id", "=", int(crm_id.removeprefix(PREFIJO))]],
            fields=["active", "won_status"],
            context=CON_PERDIDOS,
        )
        return bool(fichas) and fichas[0]["active"] and fichas[0]["won_status"] == "pending"

    def enlace(self, crm_id: str) -> str | None:
        if not crm_id.startswith(PREFIJO):
            return None
        return f"{ajustes().odoo_url_publica}/odoo/crm/{crm_id.removeprefix(PREFIJO)}"

    def _llamar(self, metodo: str, modelo: str = "crm.lead", **argumentos: Any) -> Any:
        try:
            respuesta = self._cliente.post(f"/json/2/{modelo}/{metodo}", json=argumentos)
        except httpx.TransportError as e:
            raise ErrorTemporal("No se ha podido conectar con Odoo.") from e
        if respuesta.status_code >= 500 or respuesta.status_code == 429:
            raise ErrorTemporal(f"Odoo no está disponible (error {respuesta.status_code}).")
        if respuesta.status_code != 200:
            raise ErrorDefinitivo(
                f"Odoo ha rechazado la petición (error {respuesta.status_code}). "
                "Revisa ODOO_API_KEY y los permisos del usuario de los agentes."
            )
        return respuesta.json()
