from app.agentes.base import Agente, revisar_borrador
from app.ia import ia
from app.modelos import Mensaje, TipoMensaje


class Redactor(Agente):
    clave = "redactor"
    nombre = "Bruno"
    puesto = "Escribe el borrador de la respuesta"
    fases = ("Preparando", "Escribiendo", "Revisando")

    def titulo(self, lead):
        return f"Responder a {lead.nombre}"

    def trabajar(self, lead, fase):
        fase("Preparando")
        fase("Escribiendo")
        borrador = ia().redactar_respuesta(lead)
        fase("Revisando")
        return revisar_borrador(borrador)

    def guardar(self, sesion, lead, resultado):
        sesion.add(
            Mensaje(
                lead_id=lead.id,
                tipo=TipoMensaje.RESPUESTA,
                asunto=resultado.asunto,
                cuerpo=resultado.cuerpo,
            )
        )
        return []
