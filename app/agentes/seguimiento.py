from app.agentes.base import Agente, revisar_borrador
from app.crm import crm
from app.ia import ia
from app.modelos import EstadoLead, Mensaje, TipoMensaje


class Seguimiento(Agente):
    clave = "seguimiento"
    nombre = "Nico"
    puesto = "Vuelve a escribir a quien no contesta"
    fases = ("Repasando", "Escribiendo", "Revisando")

    def titulo(self, lead):
        return f"Seguir a {lead.nombre}"

    def trabajar(self, lead, fase):
        fase("Repasando")
        if lead.crm_id and not crm().sigue_abierto(lead.crm_id):
            return None
        fase("Escribiendo")
        borrador = ia().redactar_seguimiento(lead)
        fase("Revisando")
        return revisar_borrador(borrador)

    def guardar(self, sesion, lead, resultado):
        if resultado is None:
            # Ya es cliente o ha dicho que no: insistirle sería un error.
            lead.estado = EstadoLead.CERRADO
            return []
        sesion.add(
            Mensaje(
                lead_id=lead.id,
                tipo=TipoMensaje.SEGUIMIENTO,
                asunto=resultado.asunto,
                cuerpo=resultado.cuerpo,
            )
        )
        if lead.estado != EstadoLead.CERRADO:
            lead.estado = EstadoLead.EN_SEGUIMIENTO
        return []
