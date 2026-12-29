"""IA de mentira: reglas sencillas, sin clave y sin coste. Para probar y para los tests."""

from app.config import ajustes
from app.ia.base import Borrador, Cualificacion, DatosLead

SUMAN = {
    "presupuesto": 25,
    "contratar": 25,
    "urgente": 20,
    "precio": 15,
    "reunión": 15,
    "empleados": 15,
    "migrar": 10,
    "servidor": 10,
}
RESTAN = {"seo": 40, "prácticas": 30, "gratis": 25, "oferta exclusiva": 40}


class IASimulada:
    def cualificar(self, lead: DatosLead) -> Cualificacion:
        mensaje = lead.mensaje.lower()
        a_favor = [p for p in SUMAN if p in mensaje]
        en_contra = [p for p in RESTAN if p in mensaje]
        puntos = 30 + sum(SUMAN[p] for p in a_favor) - sum(RESTAN[p] for p in en_contra)
        pistas = ", ".join(a_favor + en_contra) or "ninguna palabra clave"
        return Cualificacion(
            puntuacion=max(0, min(100, puntos)),
            resumen=lead.mensaje.strip()[:160] or "Sin mensaje",
            motivo=f"Puntuación simulada. Ha contado: {pistas}.",
        )

    def redactar_respuesta(self, lead: DatosLead) -> Borrador:
        return Borrador(
            asunto=f"Tu consulta a {ajustes().empresa_nombre}",
            cuerpo=(
                f"Hola, {lead.nombre}:\n\n"
                "Gracias por escribirnos. Hemos leído tu mensaje y creemos que podemos ayudarte.\n\n"
                "¿Te viene bien una llamada de 15 minutos esta semana para ver los detalles?\n\n"
                f"Un saludo,\n{ajustes().empresa_nombre}"
            ),
        )

    def redactar_seguimiento(self, lead: DatosLead) -> Borrador:
        return Borrador(
            asunto="¿Seguimos adelante?",
            cuerpo=(
                f"Hola, {lead.nombre}:\n\n"
                "Te escribimos hace unos días y no queríamos dejar tu consulta en el aire. "
                "Si sigues interesado o interesada, dinos qué día te viene bien y hablamos.\n\n"
                f"Un saludo,\n{ajustes().empresa_nombre}"
            ),
        )
