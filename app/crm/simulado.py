"""Un CRM de mentira, para probar sin Odoo. Guarda los contactos en una tabla propia."""

from sqlalchemy.dialects.postgresql import insert

from app.db import abrir_sesion
from app.ia.base import DatosLead
from app.modelos import ContactoCRM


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

    def sigue_abierto(self, crm_id: str) -> bool:
        return True

    def enlace(self, crm_id: str) -> str | None:
        return None
