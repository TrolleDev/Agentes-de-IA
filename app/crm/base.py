"""Lo que cualquier CRM (la agenda de clientes de la empresa) tiene que saber hacer."""

from typing import Protocol

from app.ia.base import DatosLead


class CRM(Protocol):
    def guardar_contacto(self, lead: DatosLead) -> str:
        """Apunta el lead y devuelve su identificador. Repetirlo no crea duplicados."""
        ...

    def sigue_abierto(self, crm_id: str) -> bool:
        """Falso si alguien ya lo ha ganado, perdido o borrado en el CRM."""
        ...

    def enlace(self, crm_id: str) -> str | None:
        """Dirección para abrir la ficha en el navegador, si la hay."""
        ...
