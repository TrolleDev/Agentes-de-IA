"""El CRM es la agenda de clientes de la empresa. Aquí, uno simulado con la misma interfaz."""

from typing import Protocol

from sqlalchemy.dialects.postgresql import insert

from app.db import abrir_sesion
from app.ia.base import DatosLead
from app.modelos import ContactoCRM


class CRM(Protocol):
    def guardar_contacto(self, lead: DatosLead) -> str:
        """Crea el contacto o lo actualiza si ya existe, y devuelve su identificador."""
        ...


class CRMSimulado:
    def guardar_contacto(self, lead: DatosLead) -> str:
        datos = {
            "nombre": lead.nombre,
            "empresa": lead.empresa,
            "notas": f"Puntuación {lead.puntuacion}. {lead.resumen}",
        }
        orden = (
            insert(ContactoCRM)
            .values(email=lead.email, **datos)
            .on_conflict_do_update(index_elements=[ContactoCRM.email], set_=datos)
            .returning(ContactoCRM.id)
        )
        with abrir_sesion() as sesion, sesion.begin():
            return f"CRM-{sesion.scalar(orden):04d}"


def crm() -> CRM:
    return CRMSimulado()
