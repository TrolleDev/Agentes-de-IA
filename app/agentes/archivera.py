from app.agentes.base import Agente
from app.crm import crm
from app.modelos import EstadoLead


class Archivera(Agente):
    clave = "archivera"
    nombre = "Carmen"
    puesto = "Apunta los contactos en el CRM"
    fases = ("Buscando ficha", "Guardando")

    def titulo(self, lead):
        return f"Archivar a {lead.nombre}"

    def trabajar(self, lead, fase):
        fase("Buscando ficha")
        fase("Guardando")
        return crm().guardar_contacto(lead)

    def guardar(self, sesion, lead, resultado):
        lead.crm_id = resultado
        if lead.estado == EstadoLead.CUALIFICADO:
            lead.estado = EstadoLead.SINCRONIZADO
        return []
