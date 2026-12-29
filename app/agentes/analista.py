from app.agentes.base import Agente
from app.ia import ia
from app.modelos import Categoria, EstadoLead


def categoria_de(puntuacion: int) -> Categoria:
    if puntuacion >= 70:
        return Categoria.CALIENTE
    if puntuacion >= 40:
        return Categoria.TEMPLADO
    return Categoria.FRIO


class Analista(Agente):
    clave = "analista"
    nombre = "Vera"
    puesto = "Analiza cada lead y le pone nota"
    fases = ("Leyendo", "Analizando", "Puntuando")

    def titulo(self, lead):
        return f"Analizar a {lead.nombre}"

    def trabajar(self, lead, fase):
        fase("Leyendo")
        fase("Analizando")
        resultado = ia().cualificar(lead)
        fase("Puntuando")
        return resultado

    def guardar(self, sesion, lead, resultado):
        lead.puntuacion = resultado.puntuacion
        lead.categoria = categoria_de(resultado.puntuacion)
        lead.resumen = resultado.resumen
        lead.motivo = resultado.motivo
        lead.estado = EstadoLead.CUALIFICADO
        # A los fríos no se les prepara respuesta, pero quedan apuntados en el CRM.
        return ["archivera"] if lead.categoria == Categoria.FRIO else ["redactor", "archivera"]
