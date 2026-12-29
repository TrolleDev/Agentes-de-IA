"""Pasa a Odoo los leads que se archivaron antes de conectarlo. Se puede repetir sin miedo.

Se ejecuta a mano: python -m app.archivar_pendientes
"""

from sqlalchemy import or_, select

from app.config import ajustes
from app.crm.odoo import PREFIJO
from app.db import abrir_sesion
from app.modelos import EstadoLead, Lead
from app.tareas import crear_tarea


def archivar_pendientes() -> int:
    if ajustes().crm_proveedor != "odoo":
        raise SystemExit("Primero hay que conectar Odoo: CRM_PROVEEDOR=odoo")
    with abrir_sesion() as sesion, sesion.begin():
        leads = sesion.scalars(
            select(Lead).where(
                Lead.estado != EstadoLead.NUEVO,
                or_(Lead.crm_id.is_(None), ~Lead.crm_id.startswith(PREFIJO)),
            )
        )
        # El trabajador las recogerá en su próximo repaso, en unos segundos.
        nuevas = [crear_tarea(sesion, "archivera", lead) for lead in leads]
    return len([n for n in nuevas if n is not None])


if __name__ == "__main__":
    print(f"Leads encargados a Carmen: {archivar_pendientes()}")
