"""Comprueba si la IA valora bien unos leads inventados con respuesta conocida.

Se ejecuta a mano (python -m app.evaluar), porque con Gemini gasta peticiones.
"""

import json
import time
from pathlib import Path

from app.agentes.analista import categoria_de
from app.errores import ErrorTemporal
from app.ia import ia
from app.ia.base import Cualificacion, DatosLead


def _cualificar(lead: DatosLead) -> Cualificacion:
    for espera in (5, 15):
        try:
            return ia().cualificar(lead)
        except ErrorTemporal as e:
            print(f"     {e} Lo repito en {espera} segundos.")
            time.sleep(espera)
    return ia().cualificar(lead)


def evaluar() -> tuple[int, int]:
    casos = json.loads(Path("evaluacion/casos.json").read_text(encoding="utf-8"))
    aciertos = 0
    for n, caso in enumerate(casos, 1):
        lead = DatosLead(n, "Persona de prueba", "prueba@correo.example", "", caso["mensaje"])
        resultado = _cualificar(lead)
        categoria = categoria_de(resultado.puntuacion)
        bien = categoria in caso["espera"]
        aciertos += bien
        marca = "BIEN" if bien else "MAL "
        print(f"{marca} {resultado.puntuacion:3} {categoria:9} {caso['mensaje'][:70]}")
    print(f"\n{aciertos} aciertos de {len(casos)}")
    return aciertos, len(casos)


if __name__ == "__main__":
    evaluar()
